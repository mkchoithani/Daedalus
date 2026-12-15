"""Fetch and pin a source (git URL + commit, local folder, or archive) and hash every file."""
from __future__ import annotations

import hashlib
import io
import re
import shutil
import subprocess
import tarfile
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ARCHIVE_EXT = (".zip", ".tar.gz", ".tgz", ".tar", ".tar.xz", ".tar.bz2")
SKIP_DIRS = {".git", ".hg", ".svn", "__pycache__", ".DS_Store"}

KIND_BY_EXT = {
    ".step": "step", ".stp": "step",
    ".stl": "mesh", ".obj": "mesh", ".dae": "mesh", ".ply": "mesh", ".glb": "mesh", ".gltf": "mesh", ".3mf": "mesh",
    ".urdf": "urdf", ".xacro": "urdf",
    ".csv": "bom", ".tsv": "bom", ".xlsx": "bom", ".xlsm": "bom",
    ".kicad_sch": "kicad", ".kicad_pcb": "kicad", ".kicad_pro": "kicad", ".sch": "kicad",
    ".md": "doc", ".pdf": "doc", ".txt": "doc", ".rst": "doc", ".html": "doc",
}


class NeedsApproval(Exception):
    """A download that the user has not approved yet."""

    def __init__(self, name: str, url: str, size: int | None):
        self.name, self.url, self.size = name, url, size
        size_s = f"{size / 1e6:.1f} MB" if size else "size not reported by the server"
        super().__init__(
            f"Downloading third-party files needs the user's approval.\n"
            f"  source: {name}\n  url:    {url}\n  size:   {size_s}\n"
            f"Ask the user; once they approve, re-run with --yes."
        )


@dataclass
class Fetched:
    root: Path               # folder holding the source files
    source_url: str          # recorded in provenance (no local absolute paths)
    commit: str              # commit sha, tag or archive hash
    kind: str                # git | archive | local
    notes: list[str] = field(default_factory=list)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_kind(p: Path) -> str:
    name = p.name.lower()
    for ext, kind in KIND_BY_EXT.items():
        if name.endswith(ext):
            return kind
    if name.endswith(".xml"):
        head = p.open("rb").read(4096).decode("utf-8", "replace")
        if "<mujoco" in head:
            return "mjcf"
        if "<robot" in head:
            return "urdf"
    return "other"


def walk(root: Path) -> list[Path]:
    out = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel) or p.name == ".daedalus_pin" or not p.is_file() or p.is_symlink():
            continue
        out.append(p)
    return out


def hash_tree(root: Path) -> list[dict]:
    """Every file under root with its kind, size and SHA-256 (paths relative to root, POSIX)."""
    return [
        {"path": p.relative_to(root).as_posix(), "kind": file_kind(p), "sha256": sha256_file(p), "bytes": p.stat().st_size}
        for p in walk(root)
    ]


def tree_digest(files: list[dict]) -> str:
    h = hashlib.sha256()
    for f in files:
        h.update(f"{f['path']}\0{f['sha256']}\n".encode())
    return h.hexdigest()


# ---------------------------------------------------------------- source kinds

GITHUB = re.compile(r"^(?:https?://)?(?:www\.)?github\.com/([^/]+)/([^/#@]+?)(?:\.git)?/?(?:@([0-9a-zA-Z._/-]+))?$")


def classify(source: str) -> str:
    if source.lower().endswith(ARCHIVE_EXT):
        return "archive"
    if GITHUB.match(source) or source.endswith(".git") or source.startswith(("git@", "git://")):
        return "git"
    if Path(source).expanduser().is_dir():
        return "local"
    if source.startswith(("http://", "https://")):
        return "archive"
    raise SystemExit(f"cannot tell what {source!r} is: give a git URL, an existing folder, or a .zip/.tar.gz archive")


def _probe_size(url: str) -> int | None:
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "daedalus-importer"})
        with urllib.request.urlopen(req, timeout=30) as r:
            n = r.headers.get("Content-Length")
            return int(n) if n else None
    except Exception:
        return None


def _download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "daedalus-importer"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def _extract(data: bytes, name: str, dest: Path) -> None:
    """Extract an archive into dest, dropping a single top-level folder."""
    tmp = dest.with_name(dest.name + ".extract")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    if name.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for m in z.infolist():
                target = (tmp / m.filename).resolve()
                if not str(target).startswith(str(tmp.resolve())):
                    raise SystemExit(f"archive entry escapes the target folder: {m.filename}")
            z.extractall(tmp)
    else:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as t:
            t.extractall(tmp, filter="data")
    entries = [e for e in tmp.iterdir() if e.name not in ("__MACOSX",)]
    top = entries[0] if len(entries) == 1 and entries[0].is_dir() else tmp
    shutil.rmtree(dest, ignore_errors=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(top), str(dest))
    shutil.rmtree(tmp, ignore_errors=True)


def _git(*args: str, cwd: Path | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                       env={"GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"})
    if r.returncode:
        raise SystemExit(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout.strip()


def fetch(source: str, dest: Path, commit: str | None = None, approved: bool = False) -> Fetched:
    """Bring the source to `dest` (for git and archives) or point at it (local folder) and pin it."""
    kind = classify(source)
    if kind == "local":
        root = Path(source).expanduser().resolve()
        notes = [f"read in place from a local folder ({root.name}); nothing copied"]
        pin = None
        if (root / ".git").exists():
            try:
                pin = _git("rev-parse", "HEAD", cwd=root)
                if _git("status", "--porcelain", cwd=root):
                    notes.append("the folder has uncommitted changes: the commit alone does not reproduce it; see file hashes")
            except SystemExit:
                pin = None
        files = hash_tree(root)
        return Fetched(root, f"local:{root.name}", pin or f"sha256-tree:{tree_digest(files)}", "local", notes)

    if kind == "git":
        m = GITHUB.match(source)
        if m:
            owner, repo, ref = m.group(1), m.group(2), m.group(3)
            ref = commit or ref
            url = f"https://github.com/{owner}/{repo}"
            if not ref or not re.fullmatch(r"[0-9a-f]{40}", ref):
                line = _git("ls-remote", url, ref or "HEAD")
                if not line:
                    raise SystemExit(f"{url}: ref {ref or 'HEAD'} not found")
                ref = line.split()[0]
            tar_url = f"https://codeload.github.com/{owner}/{repo}/tar.gz/{ref}"
            if dest.exists() and (dest / ".daedalus_pin").exists() and (dest / ".daedalus_pin").read_text().strip() == ref:
                return Fetched(dest, url, ref, "git", ["already fetched at this commit; reused"])
            if not approved:
                raise NeedsApproval(f"{owner}/{repo}@{ref[:12]}", tar_url, _probe_size(tar_url))
            _extract(_download(tar_url), "x.tar.gz", dest)
            (dest / ".daedalus_pin").write_text(ref + "\n")
            return Fetched(dest, url, ref, "git", [f"downloaded {tar_url}"])
        # any other git host: shallow clone, then pin
        if not approved:
            raise NeedsApproval(source, source, None)
        shutil.rmtree(dest, ignore_errors=True)
        dest.parent.mkdir(parents=True, exist_ok=True)
        _git("clone", "--quiet", source, str(dest))
        if commit:
            _git("checkout", "--quiet", commit, cwd=dest)
        pin = _git("rev-parse", "HEAD", cwd=dest)
        shutil.rmtree(dest / ".git", ignore_errors=True)
        (dest / ".daedalus_pin").write_text(pin + "\n")
        return Fetched(dest, source, pin, "git", [f"cloned {source}"])

    # archive: local file or URL
    if source.startswith(("http://", "https://")):
        if not approved:
            raise NeedsApproval(source.rsplit("/", 1)[-1], source, _probe_size(source))
        data = _download(source)
        url = source
    else:
        p = Path(source).expanduser()
        if not p.is_file():
            raise SystemExit(f"archive not found: {source}")
        data = p.read_bytes()
        url = f"local:{p.name}"
    digest = hashlib.sha256(data).hexdigest()
    _extract(data, source, dest)
    (dest / ".daedalus_pin").write_text(f"sha256:{digest}\n")
    return Fetched(dest, url, f"sha256:{digest}", "archive", [f"archive sha256 {digest}"])

// "Start from an existing design": a UI over the importer's outputs (imports/<id>/), read at build time.
// There is no backend yet: reading a source shows the matching import if there is one, else the sample.

import { useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { AnimatePresence, motion } from 'motion/react'
import { AlertTriangle, ArrowRight, Check, CircleDashed, FileBox, FileCode2, FileSpreadsheet, FileText, GitBranch, Loader2, ShieldCheck, Upload, X } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { Panel, PanelTitle } from '@/components/kit'
import { IMPORTS, bySeverity, type ImportEntry } from '@/data/imports'

const KINDS: { re: RegExp; kind: string; reads: string; icon: typeof FileBox }[] = [
  { re: /\.(step|stp)$/i, kind: 'STEP', reads: 'solid bodies and their names', icon: FileBox },
  { re: /\.(stl|obj|glb|gltf|3mf)$/i, kind: 'Mesh', reads: 'shapes only (no joints)', icon: FileBox },
  { re: /\.urdf$/i, kind: 'URDF', reads: 'joint tree, axes, limits, masses', icon: FileCode2 },
  { re: /\.(xml|mjcf)$/i, kind: 'MJCF', reads: 'joint tree, actuators, masses', icon: FileCode2 },
  { re: /\.(csv|xlsx|xls)$/i, kind: 'Parts list', reads: 'parts, quantities, vendors', icon: FileSpreadsheet },
  { re: /\.(kicad_pcb|kicad_sch|kicad_pro)$/i, kind: 'KiCad', reads: 'boards and connectors', icon: FileCode2 },
  { re: /\.(md|pdf|txt)$/i, kind: 'Docs', reads: 'actuator models, print settings', icon: FileText },
]
const kindOf = (name: string) => KINDS.find(k => k.re.test(name)) ?? { kind: 'Other', reads: 'kept for reference', icon: FileText }

const COMPAT: Record<string, { label: string; detail: string; tone: string }> = {
  compatible: { label: 'Compatible', detail: 'Permissive licence: the files can be committed with their notice.', tone: 'text-done' },
  copyleft_local_only: { label: 'Copyleft: local only', detail: 'GPL / CC BY-SA: files stay on your machine; only our own outputs are committed.', tone: 'text-warn' },
  unknown: { label: 'Unknown licence', detail: 'Daedalus stops and asks you before reading further.', tone: 'text-warn' },
  incompatible: { label: 'Incompatible', detail: 'Not imported.', tone: 'text-bad' },
}

const fmtBytes = (n?: number) => (n === undefined ? '' : n > 1e6 ? `${(n / 1e6).toFixed(1)} MB` : n > 1e3 ? `${(n / 1e3).toFixed(0)} kB` : `${n} B`)

export function ImportFlow({ initialSource = '' }: { initialSource?: string }) {
  const [tab, setTab] = useState<'repo' | 'files'>('repo')
  const [url, setUrl] = useState(initialSource)
  const [files, setFiles] = useState<File[]>([])
  const [over, setOver] = useState(false)
  const [running, setRunning] = useState(false)
  const [result, setResult] = useState<{ entry: ImportEntry; matched: boolean } | null>(() => (initialSource ? match(initialSource) : null))
  const input = useRef<HTMLInputElement>(null)

  const read = () => {
    if (running) return
    setRunning(true)
    setResult(null)
    setTimeout(() => { setRunning(false); setResult(match(tab === 'repo' ? url : files.map(f => f.name).join(' '))) }, 1100)
  }
  const canRead = tab === 'repo' ? /^https?:\/\/\S+/.test(url.trim()) : files.length > 0

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_1.35fr]">
      <Panel className="p-6">
        <PanelTitle hint="Open-source repo or your own files">Your existing design</PanelTitle>
        <div className="mb-4 flex gap-1 rounded-xl bg-white/[0.03] p-1">
          {([['repo', GitBranch, 'Repository URL'], ['files', Upload, 'Upload files']] as const).map(([id, Icon, label]) => (
            <button key={id} onClick={() => setTab(id)}
              className={cn('relative flex flex-1 items-center justify-center gap-2 rounded-lg py-2 text-xs font-medium transition', tab === id ? 'text-foreground' : 'text-muted-foreground hover:text-foreground')}>
              {tab === id && <motion.span layoutId="import-tab" className="absolute inset-0 rounded-lg bg-white/[0.07] ring-1 ring-white/10" />}
              <Icon className={cn('relative size-3.5', tab === id && 'text-teal')} /> <span className="relative">{label}</span>
            </button>
          ))}
        </div>

        {tab === 'repo' ? (
          <div className="space-y-3">
            <Input value={url} onChange={e => setUrl(e.target.value)} placeholder="https://github.com/owner/robot-design" onKeyDown={e => e.key === 'Enter' && canRead && read()} />
            <p className="text-xs text-muted-foreground">Daedalus pins the exact commit or release and records a SHA-256 for every file, so the import can be repeated.</p>
            {IMPORTS.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                Try:
                {IMPORTS.map(i => i.report?.sourceUrl && (
                  <button key={i.id} onClick={() => setUrl(i.report!.sourceUrl!)} className="rounded-full px-2.5 py-1 font-mono text-[11px] ring-1 ring-white/10 hover:text-teal hover:ring-teal/40">
                    {i.report.sourceUrl.replace(/^https?:\/\//, '')}{i.fixture ? ' (sample)' : ''}
                  </button>
                ))}
              </div>
            )}
          </div>
        ) : (
          <div className="space-y-3">
            <input ref={input} type="file" multiple hidden onChange={e => setFiles(f => [...f, ...Array.from(e.target.files ?? [])])} />
            <motion.button type="button" onClick={() => input.current?.click()} whileHover={{ scale: 1.01 }}
              onDragOver={e => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)}
              onDrop={e => { e.preventDefault(); setOver(false); setFiles(f => [...f, ...Array.from(e.dataTransfer.files ?? [])]) }}
              className={cn('flex w-full flex-col items-center gap-2 rounded-2xl border border-dashed p-6 text-center transition-colors', over ? 'border-teal bg-teal/10' : 'border-white/15 hover:border-teal/60 hover:bg-teal/[0.04]')}>
              <span className="grid size-10 place-items-center rounded-xl bg-teal/10 ring-1 ring-teal/30"><Upload className="size-5 text-teal" /></span>
              <span className="font-display text-sm font-semibold">Drop CAD, URDF/MJCF, parts lists or KiCad files</span>
              <span className="text-xs text-muted-foreground">They stay in your browser in this demo</span>
            </motion.button>
            {files.length > 0 && (
              <ul className="divide-y divide-white/5 rounded-xl ring-1 ring-white/5">
                {files.map((f, i) => {
                  const k = kindOf(f.name)
                  return (
                    <li key={`${f.name}-${i}`} className="flex items-center gap-3 px-3 py-2 text-xs">
                      <k.icon className="size-4 shrink-0 text-teal" />
                      <span className="min-w-0 flex-1 truncate">{f.name}</span>
                      <span className="text-muted-foreground">{k.kind} · {k.reads}</span>
                      <button onClick={() => setFiles(fs => fs.filter((_, j) => j !== i))} aria-label={`Remove ${f.name}`} className="text-muted-foreground hover:text-foreground"><X className="size-3.5" /></button>
                    </li>
                  )
                })}
              </ul>
            )}
          </div>
        )}

        <Button className="mt-5 w-full" disabled={!canRead || running} onClick={read}>
          {running ? <><Loader2 className="size-4 animate-spin" /> Reading the design…</> : <>Read the design <ArrowRight className="size-4" /></>}
        </Button>

        <div className="mt-5 space-y-2 border-t border-white/5 pt-4 text-xs text-muted-foreground">
          <p className="font-display text-[10px] font-semibold uppercase tracking-[0.18em] text-teal">What happens</p>
          {['Fetch and pin the source; check the licence', 'Read CAD, joints, masses and the parts list', 'Convert to a Daedalus robot spec (the original is never edited)', 'Check it with the same tools we use for our own robots', 'Propose corrections you can accept or reject, one by one'].map((s, i) => (
            <p key={s} className="flex gap-2"><span className="font-mono text-teal">{i + 1}</span>{s}</p>
          ))}
        </div>
      </Panel>

      <div className="min-w-0">
        <AnimatePresence mode="wait">
          {running ? (
            <motion.div key="run" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
              <Panel className="grid h-full min-h-[420px] place-items-center p-6 text-sm text-muted-foreground">
                <span className="flex items-center gap-2"><Loader2 className="size-4 animate-spin text-teal" /> Fetching, hashing and reading files…</span>
              </Panel>
            </motion.div>
          ) : result ? (
            <motion.div key={result.entry.id} initial={{ opacity: 0, y: 10, filter: 'blur(6px)' }} animate={{ opacity: 1, y: 0, filter: 'blur(0px)' }} exit={{ opacity: 0 }}>
              <ImportReportCard entry={result.entry} matched={result.matched} />
            </motion.div>
          ) : (
            <motion.div key="empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
              <Panel className="grid h-full min-h-[420px] place-items-center p-6 text-center text-sm text-muted-foreground">
                <div>
                  <CircleDashed className="mx-auto mb-3 size-6 text-teal" />
                  <p>Paste a repo link or drop files, then read the design.</p>
                  <p className="mt-1 text-xs">You will see what Daedalus found before anything is imported.</p>
                </div>
              </Panel>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}

function match(source: string): { entry: ImportEntry; matched: boolean } | null {
  if (!IMPORTS.length) return null
  const s = source.trim().toLowerCase().replace(/\/+$/, '')
  const hit = IMPORTS.find(i => i.report?.sourceUrl && s.includes(i.report.sourceUrl.toLowerCase().replace(/^https?:\/\//, '').replace(/\/+$/, '')))
  return { entry: hit ?? IMPORTS[0], matched: !!hit }
}

function ImportReportCard({ entry, matched }: { entry: ImportEntry; matched: boolean }) {
  const r = entry.report
  const spec = entry.imported
  const cs = useMemo(() => [...(entry.corrections?.corrections ?? [])].sort(bySeverity), [entry])
  const compat = r?.licenseCompat ? COMPAT[r.licenseCompat] : null
  const n = (s: string) => cs.filter(c => c.severity === s).length
  return (
    <Panel className="p-6">
      <PanelTitle hint={entry.fixture ? 'Sample import (the importer is not connected in this build)' : `Imported ${r?.importedAt?.slice(0, 10) ?? ''}`}>What Daedalus found</PanelTitle>
      {!matched && (
        <p className="mb-4 flex items-start gap-2 rounded-xl border border-warn/30 bg-warn/[0.06] p-3 text-xs">
          <AlertTriangle className="mt-0.5 size-3.5 shrink-0 text-warn" />
          <span>The importer isn't connected yet, so this shows {entry.fixture ? 'the sample import' : `the latest import (${entry.id})`} instead of reading your source.</span>
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-[1fr_auto]">
        <div className="min-w-0">
          <p className="font-display text-xl font-semibold">{spec.name}</p>
          <p className="mt-1 text-[13px] text-muted-foreground">{spec.summary ?? spec.description}</p>
          {r?.sourceUrl && <p className="mt-2 truncate font-mono text-[11px] text-muted-foreground">{r.sourceUrl}{r.commit && ` @ ${r.commit}`}</p>}
        </div>
        {r?.license && (
          <div className="rounded-xl bg-white/[0.03] p-3 text-xs ring-1 ring-white/5 sm:w-56">
            <p className={cn('flex items-center gap-1.5 font-medium', compat?.tone)}><ShieldCheck className="size-3.5" /> {r.license} · {compat?.label ?? r.licenseCompat}</p>
            {compat && <p className="mt-1 text-muted-foreground">{compat.detail}</p>}
          </div>
        )}
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          ['Parts', r?.summary.parts ?? spec.parts.length],
          ['Moving joints', r?.summary.moving_joints ?? spec.joints.filter(j => j.type !== 'fixed').length],
          ['Actuators matched', r?.summary.actuators_matched ?? spec.parts.filter(p => p.layer === 'actuators').length],
          ['Corrections', cs.length],
        ].map(([k, v]) => (
          <div key={k as string} className="rounded-xl bg-white/[0.03] p-3 ring-1 ring-white/5">
            <p className="font-display text-2xl font-semibold tabular-nums text-gradient">{v}</p>
            <p className="text-[11px] text-muted-foreground">{k}</p>
          </div>
        ))}
      </div>

      {r && r.steps.length > 0 && (
        <ol className="mt-5 space-y-1.5">
          {r.steps.map((s, i) => (
            <motion.li key={s.name} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.08 * i }} className="flex items-center gap-2.5 text-[13px]">
              <span className={cn('grid size-4 place-items-center rounded-full', s.status === 'done' ? 'bg-done/20 text-done' : 'bg-warn/20 text-warn')}>
                {s.status === 'done' ? <Check className="size-2.5" /> : <AlertTriangle className="size-2.5" />}
              </span>
              <span className="font-medium">{s.name}</span>
              {s.detail && <span className="text-muted-foreground">· {s.detail}</span>}
            </motion.li>
          ))}
        </ol>
      )}

      {r && r.files.length > 0 && (
        <div className="mt-5 overflow-hidden rounded-xl ring-1 ring-white/5">
          <table className="w-full text-xs">
            <thead className="bg-white/[0.03] text-left text-[10px] uppercase tracking-[0.12em] text-muted-foreground">
              <tr><th className="px-3 py-2 font-medium">File</th><th className="px-3 py-2 font-medium">Kind</th><th className="px-3 py-2 font-medium">What we read</th><th className="px-3 py-2 text-right font-medium">Size</th></tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {r.files.map(f => (
                <tr key={f.path} className={cn(f.read === 'skipped' && 'opacity-50')}>
                  <td className="max-w-[14rem] truncate px-3 py-2 font-mono text-[11px]" title={f.sha256 ? `sha256 ${f.sha256}` : undefined}>{f.path}</td>
                  <td className="px-3 py-2 uppercase text-muted-foreground">{f.kind}</td>
                  <td className="px-3 py-2 text-muted-foreground">{f.read === 'skipped' ? `skipped · ${f.note ?? ''}` : f.note}</td>
                  <td className="px-3 py-2 text-right font-mono tabular-nums text-muted-foreground">{fmtBytes(f.sizeBytes)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {r && r.warnings.length > 0 && (
        <ul className="mt-4 space-y-1 text-xs text-muted-foreground">
          {r.warnings.map(w => <li key={w} className="flex gap-2"><AlertTriangle className="mt-0.5 size-3 shrink-0 text-warn" />{w}</li>)}
        </ul>
      )}

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-white/5 pt-4">
        <p className="text-xs text-muted-foreground">
          {cs.length ? <><span className="text-bad">{n('error')} errors</span> · <span className="text-warn">{n('warning')} warnings</span> · {n('info')} notes to review</> : 'No corrections proposed'}
        </p>
        <Button asChild>
          <Link to={`/design?import=${entry.id}`}>Review in 3D with corrections <ArrowRight className="size-4" /></Link>
        </Button>
      </div>
    </Panel>
  )
}

// Imported designs (Wave 3): the importer's outputs and the corrections, read at build time.
// Real folders `imports/<id>/` win; portal fixtures (src/fixtures/imports/) are used only when there are none.
// See docs/import-and-corrections.md and spec/corrections.schema.json.

import type { RobotSpec } from './robots'

export type Severity = 'error' | 'warning' | 'info'
export type CorrectionStatus = 'proposed' | 'accepted' | 'rejected'

export interface Correction {
  id: string
  severity: Severity
  category: string
  target: { kind: 'part' | 'joint' | 'actuator' | 'bom_item' | 'spec'; ref: string }
  field?: string
  before?: unknown
  after?: unknown
  reason: string
  evidence?: { check?: string; value?: number; limit?: number; unit?: string; details?: string }
  status: CorrectionStatus
  decided_by?: string
  decided_at?: string
  note?: string
}

export interface CorrectionsFile {
  corrections_version: string
  source_spec: string
  corrected_spec?: string
  generated_at?: string
  corrections: Correction[]
}

export interface ImportFile { path: string; kind?: string; sizeBytes?: number; sha256?: string; read?: string; note?: string }

/** What the importer reports. Read tolerantly: the importer's report format is not a contract yet. */
export interface ImportReport {
  sourceUrl: string | null
  commit: string | null
  license: string | null
  licenseCompat: string | null
  importedAt: string | null
  files: ImportFile[]
  summary: Record<string, number>
  steps: { name: string; status: string; detail?: string }[]
  warnings: string[]
}

export interface ImportEntry {
  id: string
  fixture: boolean
  report: ImportReport | null
  imported: RobotSpec
  /** The importer's corrected spec, when it wrote one; the portal recomputes it from decisions anyway. */
  corrected: RobotSpec | null
  corrections: CorrectionsFile | null
}

type Raw = Record<string, unknown>
const glob = (m: Record<string, unknown>) => m as Record<string, Raw>
const real = {
  reports: glob(import.meta.glob('../../../imports/*/import_report.json', { eager: true, import: 'default' })),
  specs: glob(import.meta.glob('../../../imports/*/*.robot.json', { eager: true, import: 'default' })),
  corrections: glob(import.meta.glob('../../../imports/*/corrections.json', { eager: true, import: 'default' })),
}
const fixtures = {
  reports: glob(import.meta.glob('../fixtures/imports/*/import_report.json', { eager: true, import: 'default' })),
  specs: glob(import.meta.glob('../fixtures/imports/*/*.robot.json', { eager: true, import: 'default' })),
  corrections: glob(import.meta.glob('../fixtures/imports/*/corrections.json', { eager: true, import: 'default' })),
}

const folderOf = (path: string) => path.split('/').slice(-2)[0]
const str = (v: unknown) => (typeof v === 'string' && v ? v : null)
const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : undefined)
const arr = (v: unknown) => (Array.isArray(v) ? (v as Raw[]) : [])

function readReport(raw: Raw | undefined, spec: RobotSpec): ImportReport | null {
  const prov = spec.provenance
  if (!raw && !prov) return null
  const r = raw ?? {}
  const summary: Record<string, number> = {}
  for (const [k, v] of Object.entries((r.summary as Raw) ?? {})) if (typeof v === 'number') summary[k] = v
  return {
    sourceUrl: str(r.source_url) ?? prov?.source_url ?? null,
    commit: str(r.commit) ?? prov?.commit ?? null,
    license: str(r.license) ?? prov?.license ?? null,
    licenseCompat: str(r.license_compat) ?? prov?.license_compat ?? null,
    importedAt: str(r.imported_at) ?? prov?.imported_at ?? null,
    files: (arr(r.files).length ? arr(r.files) : (prov?.files ?? []) as unknown as Raw[]).map(f => ({
      path: str(f.path) ?? '?', kind: str(f.kind) ?? undefined, sizeBytes: num(f.size_bytes), sha256: str(f.sha256) ?? undefined,
      read: str(f.read) ?? undefined, note: str(f.note) ?? undefined,
    })),
    summary,
    steps: arr(r.steps).map(s => ({ name: str(s.name) ?? '', status: str(s.status) ?? '', detail: str(s.detail) ?? undefined })),
    warnings: Array.isArray(r.warnings) ? r.warnings.filter((w): w is string => typeof w === 'string') : [],
  }
}

function collect(src: typeof real, fixture: boolean): ImportEntry[] {
  const ids = new Set([...Object.keys(src.specs), ...Object.keys(src.reports)].map(folderOf))
  const out: ImportEntry[] = []
  for (const id of ids) {
    const specs = Object.entries(src.specs).filter(([p]) => folderOf(p) === id)
    const imported = specs.find(([p]) => p.endsWith('.imported.robot.json'))?.[1] as unknown as RobotSpec | undefined
    const corrected = specs.find(([p]) => !p.endsWith('.imported.robot.json'))?.[1] as unknown as RobotSpec | undefined
    const base = imported ?? corrected
    if (!base) continue
    const report = Object.entries(src.reports).find(([p]) => folderOf(p) === id)?.[1]
    const corrections = Object.entries(src.corrections).find(([p]) => folderOf(p) === id)?.[1] as unknown as CorrectionsFile | undefined
    out.push({ id, fixture, report: readReport(report, base), imported: base, corrected: corrected ?? null, corrections: corrections ?? null })
  }
  return out
}

const REAL = collect(real, false)
export const IMPORTS: ImportEntry[] = REAL.length ? REAL : collect(fixtures, true)
export const importById = (id: string | null) => (id ? IMPORTS.find(i => i.id === id) ?? null : null)

/* ------------------------------------------------------------------ applying corrections */

const SEVERITY_ORDER: Record<Severity, number> = { error: 0, warning: 1, info: 2 }
export const bySeverity = (a: Correction, b: Correction) => SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity]

/** The corrected spec: the imported spec with every accepted correction's `after` written at its `field`. */
export function applyCorrections(spec: RobotSpec, corrections: Correction[], status: Record<string, CorrectionStatus>): RobotSpec {
  const out = structuredClone(spec) as unknown as Raw
  for (const c of corrections) {
    if ((status[c.id] ?? c.status) !== 'accepted' || !c.field || c.after === undefined) continue
    setPointer(out, c.field, structuredClone(c.after))
  }
  return out as unknown as RobotSpec
}

function setPointer(doc: Raw, pointer: string, value: unknown) {
  const keys = pointer.split('/').slice(1).map(k => k.replace(/~1/g, '/').replace(/~0/g, '~'))
  let cur: Raw | unknown[] = doc
  for (let i = 0; i < keys.length - 1; i++) {
    const next: unknown = (cur as Raw)[keys[i]]
    if (next === null || typeof next !== 'object') return // pointer does not resolve: leave the spec as it is
    cur = next as Raw
  }
  ;(cur as Raw)[keys[keys.length - 1]] = value
}

/** The part to highlight in 3D for a correction: the part itself, a joint's child, or the actuator body. */
export function correctionPart(spec: RobotSpec, c: Correction): string | null {
  const { kind, ref } = c.target
  if (kind === 'part') return spec.parts.some(p => p.label === ref) ? ref : null
  if (kind === 'joint') {
    const j = spec.joints.find(j => j.name === ref)
    if (!j) return null
    return spec.parts.find(p => p.drives === j.name)?.label ?? j.child
  }
  if (kind === 'actuator') return spec.parts.find(p => p.actuator === ref)?.label ?? null
  return null
}

/* ------------------------------------------------------------------ exports */

export const formatValue = (v: unknown): string =>
  v === undefined ? '–' : Array.isArray(v) ? `[${v.map(formatValue).join(', ')}]` : typeof v === 'object' && v ? JSON.stringify(v) : String(v)

/** The corrections file with the user's decisions, ready to send back (same schema). */
export function decisionsJson(entry: ImportEntry, status: Record<string, CorrectionStatus>, now = new Date().toISOString()) {
  const file = entry.corrections!
  return {
    ...file,
    corrections: file.corrections.map(c => {
      const s = status[c.id] ?? c.status
      return s === c.status ? c : { ...c, status: s, decided_by: 'portal user', decided_at: now }
    }),
  }
}

/** A Markdown report of every correction, for sending upstream. */
export function correctionsMarkdown(entry: ImportEntry, status: Record<string, CorrectionStatus>): string {
  const spec = entry.imported
  const cs = [...(entry.corrections?.corrections ?? [])].sort(bySeverity)
  const count = (s: Severity) => cs.filter(c => c.severity === s).length
  const r = entry.report
  const lines = [
    `# Corrections for ${spec.name}`,
    '',
    r?.sourceUrl ? `Source: ${r.sourceUrl}${r.commit ? ` at ${r.commit}` : ''}` : '',
    r?.license ? `Licence: ${r.license}${r.licenseCompat ? ` (${r.licenseCompat.replace(/_/g, ' ')})` : ''}` : '',
    '',
    `Daedalus checked the design and found ${plural(cs.length, 'issue')}: ${plural(count('error'), 'error')}, ${plural(count('warning'), 'warning')}, ${plural(count('info'), 'note')}. The original files are unchanged; each item below says what we found, why it matters and what we propose.`,
    '',
    '| # | Severity | Category | Target | Before | After | Decision |',
    '|---|---|---|---|---|---|---|',
    ...cs.map((c, i) => `| ${i + 1} | ${c.severity} | ${c.category} | ${c.target.kind} \`${c.target.ref}\` | ${formatValue(c.before)} | ${formatValue(c.after)} | ${status[c.id] ?? c.status} |`),
    '',
    ...cs.flatMap((c, i) => [
      `## ${i + 1}. ${c.id} (${c.severity})`,
      '',
      c.reason,
      '',
      c.field ? `- Field: \`${c.field}\`` : '',
      c.after !== undefined ? `- Change: ${formatValue(c.before)} → ${formatValue(c.after)}` : '- No automatic fix',
      c.evidence ? `- Evidence: ${c.evidence.check ?? 'check'}${c.evidence.value !== undefined ? `, ${c.evidence.value}` : ''}${c.evidence.limit !== undefined ? ` vs limit ${c.evidence.limit}` : ''}${c.evidence.unit ? ` ${c.evidence.unit}` : ''}${c.evidence.details ? ` (${c.evidence.details})` : ''}` : '',
      `- Decision: ${status[c.id] ?? c.status}`,
      '',
    ]),
    '_Generated by Daedalus._',
  ]
  return lines.filter((l, i, a) => !(l === '' && a[i - 1] === '')).join('\n') + '\n'
}

const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? '' : 's'}`

export function download(name: string, text: string, type = 'text/plain') {
  const url = URL.createObjectURL(new Blob([text], { type }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

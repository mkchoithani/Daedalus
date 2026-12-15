import { useMemo, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { AlertOctagon, AlertTriangle, ArrowRight, Check, Crosshair, Download, FileText, Info, RotateCcw, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import { PanelTitle, Panel } from '@/components/kit'
import {
  bySeverity, correctionPart, correctionsMarkdown, decisionsJson, download, formatValue,
  type Correction, type CorrectionStatus, type ImportEntry, type Severity,
} from '@/data/imports'

const SEVERITY: Record<Severity, { label: string; icon: typeof Info; tone: string; ring: string }> = {
  error: { label: 'Errors', icon: AlertOctagon, tone: 'text-bad', ring: 'ring-bad/40 bg-bad/[0.07]' },
  warning: { label: 'Warnings', icon: AlertTriangle, tone: 'text-warn', ring: 'ring-warn/40 bg-warn/[0.06]' },
  info: { label: 'Notes', icon: Info, tone: 'text-teal', ring: 'ring-teal/30 bg-teal/[0.05]' },
}

const CATEGORY: Record<string, string> = {
  geometry: 'Geometry', kinematics: 'Kinematics', mass: 'Mass', actuator: 'Actuator', collision: 'Collision', bom: 'Parts list',
  printability: 'Printability', simulation: 'Simulation', licence: 'Licence', naming: 'Naming', other: 'Other',
}

/** Every change Daedalus proposes to an imported design, next to the original. Decisions are local for now. */
export function CorrectionsPanel({ entry, status, onStatus, highlighted, onHighlight }: {
  entry: ImportEntry
  status: Record<string, CorrectionStatus>
  onStatus: (id: string, s: CorrectionStatus) => void
  highlighted: string | null
  onHighlight: (c: Correction, part: string | null) => void
}) {
  const all = useMemo(() => [...(entry.corrections?.corrections ?? [])].sort(bySeverity), [entry])
  const [filter, setFilter] = useState<Severity | 'all'>('all')
  const shown = filter === 'all' ? all : all.filter(c => c.severity === filter)
  const decided = all.filter(c => (status[c.id] ?? c.status) !== 'proposed').length
  const accepted = all.filter(c => (status[c.id] ?? c.status) === 'accepted').length

  if (!entry.corrections) {
    return (
      <Panel className="p-6">
        <PanelTitle hint="The corrections workstream has not checked this design yet">Corrections</PanelTitle>
        <p className="text-sm text-muted-foreground">No corrections file for this import.</p>
      </Panel>
    )
  }

  return (
    <Panel className="p-6">
      <PanelTitle hint={`${accepted} accepted · ${decided} of ${all.length} decided · the original files are never changed`}>Corrections</PanelTitle>

      <div className="mb-4 flex flex-wrap items-center gap-2">
        {(['all', 'error', 'warning', 'info'] as const).map(f => {
          const n = f === 'all' ? all.length : all.filter(c => c.severity === f).length
          if (f !== 'all' && !n) return null
          const S = f === 'all' ? null : SEVERITY[f]
          return (
            <button key={f} onClick={() => setFilter(f)}
              className={cn('flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ring-1 transition',
                filter === f ? 'bg-white/[0.08] text-foreground ring-white/20' : 'text-muted-foreground ring-white/5 hover:text-foreground')}>
              {S && <S.icon className={cn('size-3.5', S.tone)} />} {S ? S.label : 'All'} <span className="tabular-nums opacity-70">{n}</span>
            </button>
          )
        })}
        <span className="flex-1" />
        <button onClick={() => download(`${entry.id}.corrections.json`, JSON.stringify(decisionsJson(entry, status), null, 2) + '\n', 'application/json')}
          className="flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium text-muted-foreground ring-1 ring-white/10 transition hover:text-foreground">
          <Download className="size-3.5" /> Decisions (JSON)
        </button>
        <button onClick={() => download(`${entry.id}-corrections.md`, correctionsMarkdown(entry, status), 'text/markdown')}
          className="flex items-center gap-1.5 rounded-full bg-teal/15 px-3 py-1 text-xs font-medium text-teal ring-1 ring-teal/40 transition hover:bg-teal/25">
          <FileText className="size-3.5" /> Report (Markdown)
        </button>
      </div>

      <ul className="space-y-2">
        <AnimatePresence initial={false}>
          {shown.map(c => {
            const S = SEVERITY[c.severity]
            const st = status[c.id] ?? c.status
            const part = correctionPart(entry.imported, c)
            const active = highlighted === c.id
            return (
              <motion.li key={c.id} layout initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
                className={cn('rounded-xl p-3.5 ring-1 transition', active ? S.ring : 'ring-white/5 hover:ring-white/10', st === 'rejected' && 'opacity-55')}>
                <div className="flex items-start gap-3">
                  <S.icon className={cn('mt-0.5 size-4 shrink-0', S.tone)} />
                  <button className="min-w-0 flex-1 text-left" onClick={() => onHighlight(c, part)} title={part ? 'Show this part in 3D' : undefined}>
                    <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[13px]">
                      <span className="font-medium">{CATEGORY[c.category] ?? c.category}</span>
                      <span className="font-mono text-[11px] text-muted-foreground">{c.target.kind} · {c.target.ref}</span>
                      {part && <Crosshair className="size-3 text-teal" />}
                    </div>
                    <p className="mt-1 text-[13px] leading-relaxed text-muted-foreground">{c.reason}</p>
                    <div className="mt-2 flex flex-wrap items-center gap-2 text-[12px]">
                      {c.after !== undefined ? (
                        <span className="flex items-center gap-2 rounded-lg bg-white/[0.03] px-2 py-1 font-mono">
                          <span className="text-bad/90 line-through decoration-bad/50">{formatValue(c.before)}</span>
                          <ArrowRight className="size-3 text-muted-foreground" />
                          <span className="text-done">{formatValue(c.after)}</span>
                        </span>
                      ) : (
                        <span className="rounded-lg bg-white/[0.03] px-2 py-1 text-muted-foreground">No automatic fix</span>
                      )}
                      {c.evidence && (
                        <span className="text-[11px] text-muted-foreground">
                          {c.evidence.check}{c.evidence.value !== undefined && `: ${c.evidence.value}`}{c.evidence.limit !== undefined && ` vs ${c.evidence.limit}`}{c.evidence.unit && ` ${c.evidence.unit}`}
                          {c.evidence.details && ` · ${c.evidence.details}`}
                        </span>
                      )}
                    </div>
                  </button>
                  <div className="flex shrink-0 items-center gap-1">
                    {st === 'proposed' ? (
                      <>
                        <button onClick={() => onStatus(c.id, 'accepted')} className="flex items-center gap-1 rounded-full bg-teal/15 px-2.5 py-1 text-[11px] font-medium text-teal ring-1 ring-teal/40 transition hover:bg-teal/25">
                          <Check className="size-3" /> Accept
                        </button>
                        <button onClick={() => onStatus(c.id, 'rejected')} className="flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-medium text-muted-foreground ring-1 ring-white/10 transition hover:text-foreground">
                          <X className="size-3" /> Reject
                        </button>
                      </>
                    ) : (
                      <>
                        <span className={cn('rounded-full px-2.5 py-1 text-[11px] font-medium', st === 'accepted' ? 'bg-done/15 text-done' : 'bg-white/[0.06] text-muted-foreground')}>
                          {st === 'accepted' ? 'Accepted' : 'Rejected'}
                        </span>
                        <button onClick={() => onStatus(c.id, 'proposed')} aria-label="Undo decision" title="Undo decision"
                          className="grid size-6 place-items-center rounded-full text-muted-foreground hover:bg-white/10 hover:text-foreground">
                          <RotateCcw className="size-3" />
                        </button>
                      </>
                    )}
                  </div>
                </div>
              </motion.li>
            )
          })}
        </AnimatePresence>
      </ul>
    </Panel>
  )
}

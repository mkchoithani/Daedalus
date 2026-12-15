import { useEffect, useState, type ReactNode } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { Boxes, Eye, EyeOff, Layers3, MousePointerClick, ScanSearch, X } from 'lucide-react'
import { Slider } from '@/components/ui/slider'
import { Separator } from '@/components/ui/separator'
import { cn } from '@/lib/utils'
import { MARGIN_TARGET, marginColor } from '@/data/project'
import { actuatorById, actuatorRows, drivenJoint, humanize, parentJoint, partName, ratedTorque, rowMargin, type RobotSpec } from '@/data/robots'
import { LAYER_COLORS, type LayerDef, type LayerId, type LayerStates } from './layers'

function LayerRow({ def, state, onChange }: { def: LayerDef; state: LayerStates[LayerId]; onChange: (p: Partial<LayerStates[LayerId]>) => void }) {
  return (
    <motion.div layout className={cn('group rounded-xl px-2.5 py-2 transition-colors hover:bg-white/[0.04]', !state.visible && 'opacity-45')}>
      <div className="flex items-center gap-2.5">
        <span className="size-2.5 shrink-0 rounded-[3px] ring-1 ring-white/20" style={{ background: def.color, boxShadow: state.visible ? `0 0 10px ${def.color}55` : undefined }} />
        <div className="min-w-0 flex-1">
          <p className="text-[13px] font-medium leading-tight">{def.name}</p>
          <p className="truncate text-[11px] text-muted-foreground">{def.description}</p>
        </div>
        <button aria-label={`${state.visible ? 'Hide' : 'Show'} ${def.name}`} onClick={() => onChange({ visible: !state.visible })}
          className="grid size-7 place-items-center rounded-lg text-muted-foreground transition hover:bg-white/10 hover:text-foreground">
          {state.visible ? <Eye className="size-3.5" /> : <EyeOff className="size-3.5" />}
        </button>
      </div>
      <Slider className="mt-2 pl-5" min={10} max={100} step={1} value={[Math.round(state.opacity * 100)]} disabled={!state.visible}
        onValueChange={([v]) => onChange({ opacity: v / 100 })} aria-label={`${def.name} opacity`} />
    </motion.div>
  )
}

function PartsList({ spec, layers, selected, onSelect }: { spec: RobotSpec; layers: LayerStates; selected: string | null; onSelect: (p: string) => void }) {
  return (
    <div className="space-y-0.5">
      {spec.parts.map((p, i) => {
        const hidden = !layers[p.layer]?.visible
        return (
          <motion.button key={p.label} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.015 }}
            onClick={() => onSelect(p.label)} data-part={p.label}
            className={cn('flex w-full items-center gap-2.5 rounded-xl px-2.5 py-1.5 text-left transition-colors hover:bg-white/[0.05]',
              selected === p.label && 'bg-teal/12 ring-1 ring-teal/35', hidden && 'opacity-40')}>
            <span className="size-2 shrink-0 rounded-[3px]" style={{ background: LAYER_COLORS[p.layer] }} />
            <span className="min-w-0 flex-1 truncate text-[13px]">{partName(p)}</span>
            {p.side && p.side !== 'center' && <span className="font-mono text-[10px] uppercase text-muted-foreground">{p.side[0]}</span>}
            {selected === p.label && <ScanSearch className="size-3.5 text-teal" />}
          </motion.button>
        )
      })}
    </div>
  )
}

export function LayersOverlay({ spec, defs, layers, onChange, selected, onSelect, compact = false }: {
  spec: RobotSpec | null
  /** Narrow screens: start collapsed to a pill so the robot stays visible. */
  compact?: boolean
  defs: LayerDef[]
  layers: LayerStates
  onChange: (id: LayerId, p: Partial<LayerStates[LayerId]>) => void
  selected: string | null
  onSelect: (p: string) => void
}) {
  const [tab, setTab] = useState<'layers' | 'parts'>('layers')
  const [open, setOpen] = useState(!compact)
  useEffect(() => setOpen(!compact), [compact])
  const group = (kind: LayerDef['kind'], title: string) => (
    <>
      <p className="px-2.5 pb-1 pt-2 font-display text-[10px] font-semibold uppercase tracking-[0.18em] text-muted-foreground">{title}</p>
      {defs.filter(d => d.kind === kind).map(d => <LayerRow key={d.id} def={d} state={layers[d.id]} onChange={p => onChange(d.id, p)} />)}
    </>
  )
  const tabBtn = (id: typeof tab, icon: typeof Layers3, label: string) => {
    const Icon = icon
    return (
      <button onClick={() => setTab(id)} className={cn('relative flex flex-1 items-center justify-center gap-1.5 rounded-lg py-1.5 text-xs font-medium transition',
        tab === id ? 'text-foreground' : 'text-muted-foreground hover:text-foreground')}>
        {tab === id && <motion.span layoutId="layers-tab" className="absolute inset-0 rounded-lg bg-white/[0.07] ring-1 ring-white/10" transition={{ type: 'spring', bounce: 0.2, duration: 0.45 }} />}
        <Icon className={cn('relative size-3.5', tab === id && 'text-teal')} /> <span className="relative">{label}</span>
      </button>
    )
  }
  if (!open) {
    return (
      <motion.button initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} onClick={() => setOpen(true)}
        className="glass pointer-events-auto flex shrink-0 items-center gap-2 rounded-full px-3.5 py-2 text-xs font-medium text-muted-foreground transition hover:text-foreground">
        <Layers3 className="size-3.5 text-teal" /> Layers{spec ? ` · ${spec.parts.length} parts` : ''}
      </motion.button>
    )
  }
  return (
    <motion.aside initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: compact ? 0 : 0.25, duration: compact ? 0.3 : 0.6 }}
      className={cn('glass pointer-events-auto flex max-h-full shrink-0 flex-col overflow-hidden rounded-2xl', compact ? 'w-60' : 'w-64')}>
      <div className="flex gap-1 border-b border-white/5 p-1.5">
        {tabBtn('layers', Layers3, 'Layers')}
        {tabBtn('parts', Boxes, spec ? `Parts · ${spec.parts.length}` : 'Parts')}
        {compact && (
          <button onClick={() => setOpen(false)} aria-label="Collapse layers" className="grid w-7 shrink-0 place-items-center rounded-lg text-muted-foreground hover:bg-white/10 hover:text-foreground">
            <X className="size-3.5" />
          </button>
        )}
      </div>
      <div className="overflow-y-auto p-1.5">
        {tab === 'layers' ? (
          <>
            {defs.some(d => d.kind === 'model') && group('model', 'Model')}
            {defs.some(d => d.kind === 'model') && <Separator className="my-1.5 bg-white/5" />}
            {group('overlay', 'Overlays')}
          </>
        ) : spec ? (
          <PartsList spec={spec} layers={layers} selected={selected} onSelect={onSelect} />
        ) : (
          <p className="px-2.5 py-3 text-xs text-muted-foreground">No spec yet, so no parts to list.</p>
        )}
      </div>
    </motion.aside>
  )
}

export function InspectorOverlay({ spec, part, onClose, hint = true, extra }: { spec: RobotSpec | null; part: string | null; onClose: () => void; hint?: boolean; extra?: ReactNode }) {
  return (
    <AnimatePresence mode="wait">
      {spec && part ? (
        <motion.aside key={part} initial={{ opacity: 0, x: 16, filter: 'blur(6px)' }} animate={{ opacity: 1, x: 0, filter: 'blur(0px)' }} exit={{ opacity: 0, x: 12 }}
          transition={{ duration: 0.35 }} className="glass pointer-events-auto max-h-full w-[min(18rem,calc(100vw-7rem))] overflow-y-auto rounded-2xl p-4">
          <InspectorBody spec={spec} label={part} onClose={onClose} />
          {extra}
        </motion.aside>
      ) : hint ? (
        <motion.div key="hint" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
          className="glass pointer-events-auto flex items-center gap-2 rounded-full px-3.5 py-2 text-xs text-muted-foreground">
          <MousePointerClick className="size-3.5 text-teal" /> Click a part to isolate it
        </motion.div>
      ) : null}
    </AnimatePresence>
  )
}

function InspectorBody({ spec, label, onClose }: { spec: RobotSpec; label: string; onClose: () => void }) {
  const part = spec.parts.find(p => p.label === label)
  if (!part) return null
  const layerName = humanize(part.layer)
  const driven = drivenJoint(spec, part)
  const row = driven ? actuatorRows(spec).find(r => r.joint === driven.name) : undefined
  const cat = actuatorById(part.actuator)
  const mount = parentJoint(spec, label)
  const rows: [string, string][] = [['Layer', layerName]]
  if (part.side) rows.push(['Side', humanize(part.side)])
  if (mount) rows.push(['Attached to', partName(spec.parts.find(p => p.label === mount.parent) ?? { label: mount.parent, layer: 'structure' })])
  if (driven) rows.push(['Drives', `${humanize(driven.name)} · ${driven.type}`])
  if (cat) rows.push(['Motor', cat.model], ['Rated', `${ratedTorque(cat).toFixed(2)} N·m${cat.verified ? '' : ' (unverified)'}`])
  if (row?.requiredNm) rows.push(['Needs', `${row.requiredNm.toFixed(2)} N·m`])
  if (part.cad_fidelity && part.cad_fidelity !== 'modelled') rows.push(['CAD', part.cad_fidelity === 'proxy' ? 'Proxy body' : 'Vendor STEP'])
  if (part.printed) rows.push(['Printed', [part.printed.grams && `${part.printed.grams} g`, part.printed.material, part.printed.hours && `${part.printed.hours} h`].filter(Boolean).join(' · ')])
  const m = row ? rowMargin(row) : null
  const target = spec.requirements.torque_margin_target ?? MARGIN_TARGET
  return (
    <>
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-display text-[10px] font-semibold uppercase tracking-[0.18em] text-teal">Isolated part</p>
          <p className="mt-1 font-display text-xl font-semibold">{partName(part)}</p>
          <p className="font-mono text-[11px] text-muted-foreground">{label}</p>
        </div>
        <button onClick={onClose} aria-label="Back to the full robot" className="grid size-7 place-items-center rounded-lg text-muted-foreground hover:bg-white/10 hover:text-foreground"><X className="size-4" /></button>
      </div>
      {m !== null && (
        <div className="mt-4 rounded-xl border border-white/5 bg-white/[0.03] p-3">
          <div className="flex items-baseline justify-between">
            <span className="text-xs text-muted-foreground">Torque margin</span>
            <span className="font-display text-2xl font-semibold tabular-nums" style={{ color: marginColor(m) }}>{m.toFixed(2)}×</span>
          </div>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/10">
            <motion.div className="h-full rounded-full" style={{ background: marginColor(m) }} initial={{ width: 0 }} animate={{ width: `${Math.min(m / 3, 1) * 100}%` }} transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }} />
          </div>
          <p className="mt-1.5 text-[11px] text-muted-foreground">Target ≥ {target}×</p>
        </div>
      )}
      <dl className="mt-4 grid grid-cols-[84px_1fr] gap-x-3 gap-y-2 text-[13px]">
        {rows.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="text-muted-foreground">{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-4 text-[11px] text-muted-foreground"><kbd className="rounded border border-white/10 px-1 font-mono">Esc</kbd> returns to the full robot</p>
    </>
  )
}

import { AnimatePresence, motion } from 'motion/react'
import { Eye, EyeOff, Layers3, MousePointerClick, X } from 'lucide-react'
import { Slider } from '@/components/ui/slider'
import { Separator } from '@/components/ui/separator'
import { cn } from '@/lib/utils'
import { ACTUATORS, margin, marginColor, PRINT_PARTS } from '@/data/project'
import { LAYER_DEFS, layerOfPart, PART_LABELS, type LayerDef, type LayerId, type LayerStates } from './layers'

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

export function LayersOverlay({ layers, onChange }: { layers: LayerStates; onChange: (id: LayerId, p: Partial<LayerStates[LayerId]>) => void }) {
  const group = (kind: LayerDef['kind'], title: string) => (
    <>
      <p className="px-2.5 pb-1 pt-2 font-display text-[10px] font-semibold uppercase tracking-[0.18em] text-muted-foreground">{title}</p>
      {LAYER_DEFS.filter(d => d.kind === kind).map(d => <LayerRow key={d.id} def={d} state={layers[d.id]} onChange={p => onChange(d.id, p)} />)}
    </>
  )
  return (
    <motion.aside initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.25, duration: 0.6 }}
      className="glass pointer-events-auto flex max-h-full w-64 flex-col overflow-hidden rounded-2xl">
      <div className="flex items-center gap-2 border-b border-white/5 px-4 py-3">
        <Layers3 className="size-4 text-teal" />
        <span className="font-display text-sm font-semibold">Layers</span>
      </div>
      <div className="overflow-y-auto p-1.5">
        {group('model', 'Model')}
        <Separator className="my-1.5 bg-white/5" />
        {group('overlay', 'Overlays')}
      </div>
    </motion.aside>
  )
}

export function InspectorOverlay({ part, onClose }: { part: string | null; onClose: () => void }) {
  return (
    <AnimatePresence mode="wait">
      {part ? (
        <motion.aside key={part} initial={{ opacity: 0, x: 16, filter: 'blur(6px)' }} animate={{ opacity: 1, x: 0, filter: 'blur(0px)' }} exit={{ opacity: 0, x: 12 }}
          transition={{ duration: 0.35 }} className="glass pointer-events-auto w-72 rounded-2xl p-4">
          <InspectorBody part={part} onClose={onClose} />
        </motion.aside>
      ) : (
        <motion.div key="hint" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
          className="glass pointer-events-auto flex items-center gap-2 rounded-full px-3.5 py-2 text-xs text-muted-foreground">
          <MousePointerClick className="size-3.5 text-teal" /> Click a part to inspect it
        </motion.div>
      )}
    </AnimatePresence>
  )
}

function InspectorBody({ part, onClose }: { part: string; onClose: () => void }) {
  const layer = LAYER_DEFS.find(l => l.id === layerOfPart(part))!
  const act = ACTUATORS.find(a => a.part === part)
  const print = PRINT_PARTS.find(p => p.part === part || (part.startsWith('finger_') && p.part === 'finger_left'))
  const rows: [string, string][] = [['Layer', layer.name]]
  if (act) rows.push(['Joint', act.joint], ['Motor', act.motor], ['Needs', `${act.requiredNm.toFixed(2)} N·m`], ['Rated', `${act.ratedNm.toFixed(2)} N·m`])
  if (print) rows.push(['Printed', `${print.grams} g PLA · ${print.hours} h`])
  const m = act ? margin(act) : null
  return (
    <>
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-display text-[10px] font-semibold uppercase tracking-[0.18em] text-teal">Selected part</p>
          <p className="mt-1 font-display text-xl font-semibold">{PART_LABELS[part]}</p>
          <p className="font-mono text-[11px] text-muted-foreground">{part}</p>
        </div>
        <button onClick={onClose} aria-label="Close" className="grid size-7 place-items-center rounded-lg text-muted-foreground hover:bg-white/10 hover:text-foreground"><X className="size-4" /></button>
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
          <p className="mt-1.5 text-[11px] text-muted-foreground">Target ≥ 1.5×</p>
        </div>
      )}
      <dl className="mt-4 grid grid-cols-[80px_1fr] gap-x-3 gap-y-2 text-[13px]">
        {rows.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="text-muted-foreground">{k}</dt>
            <dd>{v}</dd>
          </div>
        ))}
      </dl>
    </>
  )
}

import { useState } from 'react'
import { motion } from 'motion/react'
import { AlertTriangle, Gauge, Minus, Plus, RotateCw } from 'lucide-react'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { cn } from '@/lib/utils'
import { ACTUATORS, HARDWARE_TOTAL, MARGIN_TARGET, margin, marginColor } from '@/data/project'
import { Checkpoint, GlowPill, PageHeader, Panel, PanelTitle, Stat } from '@/components/kit'
import { Page, Stagger } from '@/components/motion'
import ArmStage from '@/components/viewer/ArmStage'
import { InspectorOverlay, LayersOverlay } from '@/components/viewer/Overlays'
import { initialLayerStates, type LayerId, type LayerStates } from '@/components/viewer/layers'

function Toggle({ on, onClick, icon: Icon, children }: { on: boolean; onClick: () => void; icon: typeof Gauge; children: string }) {
  return (
    <button onClick={onClick} className={cn('flex items-center gap-2 rounded-full px-3.5 py-1.5 text-xs font-medium transition', on ? 'bg-teal/15 text-teal ring-1 ring-teal/40' : 'text-muted-foreground hover:text-foreground')}>
      <Icon className="size-3.5" /> {children}
    </button>
  )
}

export default function DesignPage() {
  const [layers, setLayers] = useState<LayerStates>(initialLayerStates)
  const [selected, setSelected] = useState<string | null>(null)
  const [colorByMargin, setColorByMargin] = useState(false)
  const [autoRotate, setAutoRotate] = useState(true)
  const [zoom, setZoom] = useState<{ n: number; dir: 1 | -1 }>({ n: 0, dir: 1 })
  const update = (id: LayerId, p: Partial<LayerStates[LayerId]>) => setLayers(l => ({ ...l, [id]: { ...l[id], ...p } }))
  const worst = Math.min(...ACTUATORS.map(margin))
  const failing = ACTUATORS.filter(a => margin(a) < MARGIN_TARGET)

  return (
    <Page>
      <PageHeader eyebrow="02 · Design & simulate" title="Your arm, sized to the task"
        subtitle="A proven 4-joint template, tuned to your spec. Every motor is checked against the torque the simulated motion needs."
        right={<GlowPill>Template · 4-joint arm</GlowPill>} />

      <Stagger className="grid grid-cols-2 gap-6 md:grid-cols-5" delay={0.15}>
        <Stat value={400} unit="mm" label="Reach from the shoulder" />
        <Stat value={0.25} decimals={2} unit="kg" label="Payload" />
        <Stat value={5} unit="DOF" label="4 joints + gripper" />
        <Stat value={HARDWARE_TOTAL} prefix="$" label="Estimated hardware cost" />
        <Stat value={worst} decimals={2} unit="×" label={`Lowest torque margin · target ${MARGIN_TARGET}×`} tone={marginColor(worst)} />
      </Stagger>

      <motion.section initial={{ opacity: 0, scale: 0.985 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1], delay: 0.1 }}
        className="relative h-[min(74vh,760px)] min-h-[560px] overflow-hidden rounded-3xl border border-line bg-ink">
        <ArmStage layers={layers} selected={selected} onSelect={setSelected} colorByMargin={colorByMargin}
          autoRotate={autoRotate && !selected} onInteract={() => setAutoRotate(false)} zoom={zoom} />
        <div className="pointer-events-none absolute inset-4 flex items-start justify-between gap-4">
          <LayersOverlay layers={layers} onChange={update} />
          <InspectorOverlay part={selected} onClose={() => setSelected(null)} />
        </div>
        <div className="glass absolute bottom-4 left-1/2 flex -translate-x-1/2 items-center gap-1 rounded-full p-1">
          <Toggle on={autoRotate} onClick={() => setAutoRotate(v => !v)} icon={RotateCw}>Turntable</Toggle>
          <Toggle on={colorByMargin} onClick={() => setColorByMargin(v => !v)} icon={Gauge}>Torque margin</Toggle>
          <span className="mx-1 h-4 w-px bg-white/10" />
          <button aria-label="Zoom out" onClick={() => setZoom(z => ({ n: z.n + 1, dir: -1 }))} className="grid size-7 place-items-center rounded-full text-muted-foreground hover:bg-white/10 hover:text-foreground"><Minus className="size-3.5" /></button>
          <button aria-label="Zoom in" onClick={() => setZoom(z => ({ n: z.n + 1, dir: 1 }))} className="grid size-7 place-items-center rounded-full text-muted-foreground hover:bg-white/10 hover:text-foreground"><Plus className="size-3.5" /></button>
        </div>
      </motion.section>

      <Panel className="p-6">
        <PanelTitle hint={`Check: every motor needs ≥ ${MARGIN_TARGET}× the torque the simulated motion demands`}>Actuators</PanelTitle>
        <Table>
          <TableHeader>
            <TableRow className="border-line hover:bg-transparent">
              {['Joint', 'Motor', 'Needs (N·m)', 'Rated (N·m)', 'Margin'].map((h, i) => (
                <TableHead key={h} className={cn('font-display text-[11px] uppercase tracking-[0.12em]', i > 1 && 'text-right')}>{h}</TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {ACTUATORS.map(a => {
              const m = margin(a)
              return (
                <TableRow key={a.joint} data-state={a.part === selected ? 'selected' : undefined} onClick={() => a.part && setSelected(a.part)}
                  className={cn('border-line data-[state=selected]:bg-teal/10', a.part && 'cursor-pointer')}>
                  <TableCell className="font-medium">{a.joint}</TableCell>
                  <TableCell className="text-muted-foreground">{a.motor}</TableCell>
                  <TableCell className="text-right font-mono tabular-nums">{a.requiredNm.toFixed(2)}</TableCell>
                  <TableCell className="text-right font-mono tabular-nums">{a.ratedNm.toFixed(2)}</TableCell>
                  <TableCell className="text-right">
                    <div className="ml-auto flex w-36 items-center justify-end gap-3">
                      <div className="h-1 flex-1 overflow-hidden rounded-full bg-white/10">
                        <div className="h-full rounded-full" style={{ width: `${Math.min(m / 4, 1) * 100}%`, background: marginColor(m) }} />
                      </div>
                      <span className="w-12 font-mono tabular-nums" style={{ color: marginColor(m) }}>{m.toFixed(2)}×</span>
                    </div>
                  </TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
        {failing.length > 0 && (
          <div className="mt-5 flex items-start gap-3 rounded-xl border border-warn/30 bg-warn/[0.06] p-3.5 text-sm">
            <AlertTriangle className="mt-0.5 size-4 shrink-0 text-warn" />
            <p>
              <span className="font-medium text-warn">{failing.map(a => a.joint).join(', ')} below target. </span>
              <span className="text-muted-foreground">{failing.map(a => `${a.joint}: ${margin(a).toFixed(2)}× vs ${MARGIN_TARGET}×.`).join(' ')} Suggested fix: a 35 kg·cm servo on the shoulder (+$6).</span>
            </p>
          </div>
        )}
      </Panel>

      <Checkpoint group="design" detail={`Review the arm, the motors and the $${HARDWARE_TOTAL} hardware estimate, then approve to generate the print kit.`} />
    </Page>
  )
}

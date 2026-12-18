import { useEffect, useMemo, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { Activity, Box, Clock, Pause, Play, X } from 'lucide-react'
import type { MotionData, ReplayClock } from '@/components/viewer/RobotStage'
import { cn } from '@/lib/utils'
import { Panel, PanelTitle } from '@/components/kit'

// Written by sim/capabilities.py into portal/public/capabilities/<robot>/manifest.json.
interface Checks { ok: boolean; fell: boolean; max_tilt_dev_deg?: number; max_slip_mm?: number; max_torque_ratio?: number; torque_joint?: string | null }
export interface CapabilityEntry {
  id: string
  title: string
  category: string
  description: string
  duration_s: number
  video: { mp4: string; webm: string; poster: string }
  motion: string
  /** `facts`: the clip's own one-line results (e.g. a trained walk), shown instead of the generic checks. */
  simulation: { engine: string; physics: boolean; kinematic_joints?: string; facts?: string[]; checks: Checks }
}
export interface Manifest {
  robot: string
  specs?: { height_m?: number; mass_kg?: number; motors?: number; moving_joints?: number; face_action_units?: number; emotions?: string[] }
  capabilities: CapabilityEntry[]
  planned?: string[]
}

const CATEGORY_ORDER = ['Locomotion', 'Poses', 'Gestures', 'Expressions', 'Balance', 'Tasks']

/** The robot's capabilities manifest, or null when it has none. */
export function useCapabilities(robotId: string | undefined) {
  const [state, setState] = useState<{ id?: string; manifest: Manifest | null }>({ manifest: null })
  useEffect(() => {
    if (!robotId) return
    let live = true
    fetch(`${import.meta.env.BASE_URL}capabilities/${robotId}/manifest.json`)
      .then(r => (r.ok && r.headers.get('content-type')?.includes('json') ? r.json() : null))
      .then((m: Manifest | null) => { if (live) setState({ id: robotId, manifest: m?.capabilities?.length ? m : null }) })
      .catch(() => { if (live) setState({ id: robotId, manifest: null }) })
    return () => { live = false }
  }, [robotId])
  return state.id === robotId ? state.manifest : null
}

export const capabilitiesBase = (robotId: string) => `${import.meta.env.BASE_URL}capabilities/${robotId}/`

/** "What it can do": clips of the robot simulated in physics, from sim/capabilities.py. Hidden when a robot has none. */
export function CapabilitiesPanel({ robotId, manifest, onReplay }: { robotId: string | undefined; manifest: Manifest | null; onReplay?: (c: CapabilityEntry) => void }) {
  const [filter, setFilter] = useState<string>('All')
  const [open, setOpen] = useState<CapabilityEntry | null>(null)
  useEffect(() => { setFilter('All'); setOpen(null) }, [robotId])

  const base = capabilitiesBase(robotId ?? '')
  const categories = useMemo(() => {
    const present = new Set(manifest?.capabilities.map(c => c.category))
    return ['All', ...CATEGORY_ORDER.filter(c => present.has(c)), ...[...present].filter(c => !CATEGORY_ORDER.includes(c))]
  }, [manifest])
  if (!manifest) return null
  const shown = manifest.capabilities.filter(c => filter === 'All' || c.category === filter)
  const engine = manifest.capabilities.find(c => !c.simulation.facts)?.simulation.engine ?? manifest.capabilities[0]?.simulation.engine

  return (
    <Panel className="p-6">
      <PanelTitle hint={<span className="flex items-center gap-1.5"><Activity className="size-3.5 shrink-0 text-teal" /><span className="hidden sm:inline">Simulated in {engine ?? 'physics'}, nothing held up</span><span className="sm:hidden">Physics sim</span></span>}>
        What it can do
      </PanelTitle>

      <SpecStrip specs={manifest.specs} count={manifest.capabilities.length} />

      <div role="tablist" aria-label="Capability type" className="-mx-1 mb-5 flex gap-1 overflow-x-auto px-1 pb-1">
        {categories.map(c => {
          const n = c === 'All' ? manifest.capabilities.length : manifest.capabilities.filter(x => x.category === c).length
          return (
            <button key={c} role="tab" aria-selected={filter === c} onClick={() => setFilter(c)}
              className={cn('relative shrink-0 rounded-full px-3.5 py-1.5 text-xs font-medium transition',
                filter === c ? 'text-ink' : 'text-muted-foreground hover:text-foreground')}>
              {filter === c && <motion.span layoutId="cap-filter" className="absolute inset-0 rounded-full bg-gradient-to-r from-teal-deep to-teal" transition={{ type: 'spring', bounce: 0.18, duration: 0.45 }} />}
              <span className="relative">{c} <span className={cn('ml-0.5 tabular-nums', filter === c ? 'text-ink/70' : 'text-muted-foreground/70')}>{n}</span></span>
            </button>
          )
        })}
      </div>

      <motion.div layout className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <AnimatePresence mode="popLayout">
          {shown.map(c => <CapabilityCard key={c.id} cap={c} base={base} onOpen={() => setOpen(c)} />)}
        </AnimatePresence>
      </motion.div>

      {!!manifest.planned?.length && (
        <p className="mt-5 text-xs text-muted-foreground">
          <span className="font-medium text-foreground">In progress: </span>{manifest.planned.join(', ')}.
        </p>
      )}

      <AnimatePresence>{open && <Player cap={open} base={base} onClose={() => setOpen(null)} onReplay={onReplay && (() => { setOpen(null); onReplay(open) })} />}</AnimatePresence>
    </Panel>
  )
}

/** The simulated robot at a glance: the model the clips were run on (sim/<robot>/), not the spec's estimates. */
function SpecStrip({ specs, count }: { specs: Manifest['specs']; count: number }) {
  if (!specs) return null
  const items: [string, string][] = []
  if (specs.height_m) items.push([`${specs.height_m.toFixed(2)} m`, 'tall'])
  if (specs.mass_kg) items.push([`${specs.mass_kg.toFixed(1)} kg`, 'simulated mass'])
  if (specs.motors) items.push([String(specs.motors), 'motors'])
  if (specs.moving_joints) items.push([String(specs.moving_joints), 'moving joints'])
  if (specs.face_action_units) items.push([String(specs.face_action_units), 'face action units'])
  if (specs.emotions?.length) items.push([String(specs.emotions.length), 'emotions'])
  items.push([String(count), 'clips checked'])
  return (
    <dl className="mb-5 grid grid-cols-2 gap-x-6 gap-y-3 rounded-xl border border-line bg-white/[0.02] px-4 py-3 sm:grid-cols-4 lg:grid-cols-7">
      {items.map(([v, l]) => (
        <div key={l} className="min-w-0">
          <dt className="sr-only">{l}</dt>
          <dd className="font-display text-lg font-semibold tabular-nums leading-tight text-foreground">{v}</dd>
          <dd className="truncate text-[11px] text-muted-foreground" title={l}>{l}</dd>
        </div>
      ))}
    </dl>
  )
}

function CapabilityCard({ cap, base, onOpen }: { cap: CapabilityEntry; base: string; onOpen: () => void }) {
  const video = useRef<HTMLVideoElement>(null)
  const [hover, setHover] = useState(false)
  // Desktop: a muted preview plays while hovered (loaded only then). Touch: tap opens the player.
  useEffect(() => {
    const v = video.current
    if (!v) return
    if (hover) { v.currentTime = 0; v.play().catch(() => {}) } else v.pause()
  }, [hover])
  return (
    <motion.button layout initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, scale: 0.97 }} transition={{ duration: 0.25 }}
      onClick={onOpen} onPointerEnter={e => e.pointerType === 'mouse' && setHover(true)} onPointerLeave={() => setHover(false)}
      aria-label={`Play: ${cap.title}`}
      className="group overflow-hidden rounded-2xl border border-line bg-ink text-left transition hover:border-teal/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal">
      <div className="relative aspect-video overflow-hidden">
        <img src={base + cap.video.poster} alt="" loading="lazy" className="absolute inset-0 size-full object-cover" />
        {hover && (
          <video ref={video} muted loop playsInline preload="auto" poster={base + cap.video.poster} className="absolute inset-0 size-full object-cover">
            <source src={base + cap.video.webm} type="video/webm" />
            <source src={base + cap.video.mp4} type="video/mp4" />
          </video>
        )}
        <span className={cn('absolute inset-0 grid place-items-center transition', hover ? 'opacity-0' : 'opacity-100')}>
          <span className="grid size-11 place-items-center rounded-full bg-ink/60 ring-1 ring-white/15 backdrop-blur transition group-hover:scale-105">
            <Play className="ml-0.5 size-4 fill-current text-foreground" />
          </span>
        </span>
        <span className="absolute left-2.5 top-2.5 rounded-full bg-ink/70 px-2 py-0.5 font-display text-[9.5px] font-semibold uppercase tracking-[0.14em] text-teal backdrop-blur">{cap.category}</span>
        <span className="absolute bottom-2.5 right-2.5 flex items-center gap-1 rounded-full bg-ink/70 px-2 py-0.5 text-[10.5px] tabular-nums text-muted-foreground backdrop-blur">
          <Clock className="size-3" />{Math.round(cap.duration_s)} s
        </span>
      </div>
      <div className="p-3.5">
        <p className="font-display text-[15px] font-semibold tracking-tight">{cap.title}</p>
        <p className="mt-1 text-[12.5px] leading-relaxed text-muted-foreground">{cap.description}</p>
      </div>
    </motion.button>
  )
}

function Player({ cap, base, onClose, onReplay }: { cap: CapabilityEntry; base: string; onClose: () => void; onReplay?: () => void }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
  const ch = cap.simulation.checks
  const facts = cap.simulation.facts ?? [
    ch.fell ? 'fell' : 'stayed up',
    ch.max_tilt_dev_deg !== undefined && `body within ${ch.max_tilt_dev_deg.toFixed(1)}° of plan`,
    ch.max_torque_ratio !== undefined && `peak motor load ${Math.round(ch.max_torque_ratio * 100)}%${ch.torque_joint ? ` (${ch.torque_joint.replace(/_/g, ' ')})` : ''}`,
    ch.max_slip_mm !== undefined && `feet moved ≤ ${Math.round(ch.max_slip_mm)} mm`,
  ].filter((f): f is string => !!f)
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={onClose}
      className="fixed inset-0 z-50 grid place-items-center bg-ink/80 p-3 backdrop-blur-sm sm:p-6" role="dialog" aria-modal="true" aria-label={cap.title}>
      <motion.div initial={{ opacity: 0, y: 12, scale: 0.98 }} animate={{ opacity: 1, y: 0, scale: 1 }} exit={{ opacity: 0, y: 8, scale: 0.98 }}
        onClick={e => e.stopPropagation()} className="glass w-full max-w-5xl overflow-hidden rounded-2xl">
        <div className="relative bg-ink">
          <video key={cap.id} autoPlay muted loop playsInline controls poster={base + cap.video.poster} className="aspect-video w-full">
            <source src={base + cap.video.webm} type="video/webm" />
            <source src={base + cap.video.mp4} type="video/mp4" />
          </video>
          <button onClick={onClose} aria-label="Close" className="absolute right-3 top-3 grid size-8 place-items-center rounded-full bg-ink/70 text-foreground ring-1 ring-white/10 backdrop-blur transition hover:bg-ink">
            <X className="size-4" />
          </button>
        </div>
        <div className="flex flex-col gap-2 p-4 sm:flex-row sm:items-start sm:justify-between sm:gap-6">
          <div>
            <p className="font-display text-[10px] font-semibold uppercase tracking-[0.18em] text-teal">{cap.category}</p>
            <p className="mt-1 font-display text-lg font-semibold">{cap.title}</p>
            <p className="mt-1 text-[13px] text-muted-foreground">{cap.description}</p>
            {onReplay && (
              <button onClick={onReplay} className="mt-3 inline-flex items-center gap-2 rounded-full bg-gradient-to-r from-teal-deep to-teal px-3.5 py-1.5 text-xs font-semibold text-ink shadow-[0_0_18px_rgba(63,180,198,0.35)] transition hover:brightness-110">
                <Box className="size-3.5" /> Replay in 3D
              </button>
            )}
          </div>
          <div className="shrink-0 text-[11.5px] text-muted-foreground sm:max-w-[19rem] sm:text-right">
            <p className="font-medium text-foreground">{cap.simulation.engine} physics, free-standing</p>
            <p className="mt-0.5">{facts.join(' · ')}</p>
            {cap.simulation.kinematic_joints && <p className="mt-0.5 text-muted-foreground/70">Posed directly: {cap.simulation.kinematic_joints}</p>}
          </div>
        </div>
      </motion.div>
    </motion.div>
  )
}

/** Controls for a capability replaying on the 3D stage: which motion, play/pause, scrub, speed, close. */
export function ReplayBar({ caps, cap, motion: data, clock, onPick, onClose, compact }: {
  caps: CapabilityEntry[]; cap: CapabilityEntry; motion: MotionData; clock: React.MutableRefObject<ReplayClock>
  onPick: (c: CapabilityEntry) => void; onClose: () => void; compact?: boolean
}) {
  const dur = (data.frames - 1) / data.fps
  const [, tick] = useState(0)
  // The stage advances the clock; this only redraws the controls (about 15 times a second).
  useEffect(() => {
    let id = 0, last = 0
    const loop = (now: number) => { if (now - last > 66) { last = now; tick(n => n + 1) } id = requestAnimationFrame(loop) }
    id = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(id)
  }, [])
  const c = clock.current
  const fmt = (t: number) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`
  return (
    <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 8 }}
      className="glass pointer-events-auto flex w-[min(40rem,calc(100%-1rem))] flex-wrap items-center gap-x-2 gap-y-1.5 rounded-2xl px-2.5 py-2">
      <span className="flex shrink-0 items-center gap-1.5 pl-1 font-display text-[10px] font-semibold uppercase tracking-[0.18em] text-teal"><Box className="size-3.5" />{compact ? '3D' : 'Replay in 3D'}</span>
      <select aria-label="Motion" value={cap.id} onChange={e => { const n = caps.find(x => x.id === e.target.value); if (n) onPick(n) }}
        className="min-w-0 flex-1 truncate rounded-full border border-line bg-ink/60 px-2.5 py-1 text-xs font-medium text-foreground outline-none focus-visible:ring-2 focus-visible:ring-teal">
        {caps.map(x => <option key={x.id} value={x.id}>{x.title}</option>)}
      </select>
      <button aria-label="Close replay" title="Close replay" onClick={onClose}
        className="grid size-7 shrink-0 place-items-center rounded-full text-muted-foreground transition hover:bg-white/10 hover:text-foreground"><X className="size-3.5" /></button>
      <div className="flex w-full items-center gap-2">
        <button aria-label={c.playing ? 'Pause' : 'Play'} title={c.playing ? 'Pause' : 'Play'} onClick={() => { c.playing = !c.playing; tick(n => n + 1) }}
          className="grid size-8 shrink-0 place-items-center rounded-full bg-teal/15 text-teal ring-1 ring-teal/40 transition hover:bg-teal/25">
          {c.playing ? <Pause className="size-3.5 fill-current" /> : <Play className="ml-0.5 size-3.5 fill-current" />}
        </button>
        <input type="range" aria-label="Position" min={0} max={dur} step={1 / data.fps} value={Math.min(c.t, dur)}
          onChange={e => { c.t = Number(e.target.value); tick(n => n + 1) }}
          onPointerDown={() => { c.playing = false; tick(n => n + 1) }}
          className="h-1 min-w-0 flex-1 cursor-pointer accent-[var(--color-teal)]" />
        <span className="w-[4.5rem] shrink-0 text-right font-mono text-[11px] tabular-nums text-muted-foreground">{fmt(c.t)} / {fmt(dur)}</span>
        <button aria-label="Playback speed" title="Playback speed" onClick={() => { c.speed = c.speed === 1 ? 0.5 : c.speed === 0.5 ? 0.25 : 1; tick(n => n + 1) }}
          className="w-11 shrink-0 rounded-full bg-white/[0.06] py-1 font-mono text-[11px] tabular-nums text-foreground transition hover:bg-white/[0.12]">{c.speed}×</button>
      </div>
    </motion.div>
  )
}

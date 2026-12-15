import { motion } from 'motion/react'
import { Eye, EyeOff } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Slider } from '@/components/ui/slider'
import { EMOTIONS, EMOTION_GLYPHS, EMOTION_LABELS, isEmotion } from './faceEmotions'

export interface EmotionOption { id: string; label: string; glyph?: string }

/** The screen face's fixed emotions as picker options. */
export const SCREEN_EMOTIONS: EmotionOption[] = EMOTIONS.map(e => ({ id: e, label: EMOTION_LABELS[e], glyph: EMOTION_GLYPHS[e] }))

/** Emotion chips for a robot face (screen or mechanical), plus the follow-the-cursor toggle for screen faces. */
export function EmotionPicker({ value, onChange, gaze, onGaze, options = SCREEN_EMOTIONS, layoutId = 'emotion-pick', className }: {
  value: string | null
  onChange: (e: string) => void
  gaze?: boolean
  onGaze?: (g: boolean) => void
  options?: EmotionOption[]
  layoutId?: string
  className?: string
}) {
  return (
    <div className={cn('flex flex-wrap items-center gap-1', className)} role="radiogroup" aria-label="Face emotion">
      {options.map(({ id: e, label, glyph }) => {
        const active = e === value
        return (
          <button key={e} role="radio" aria-checked={active} onClick={() => onChange(e)} title={label}
            className={cn('relative flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium transition',
              active ? 'text-ink' : 'text-muted-foreground hover:bg-white/[0.06] hover:text-foreground')}>
            {active && <motion.span layoutId={layoutId} className="absolute inset-0 rounded-full bg-gradient-to-r from-teal-deep to-teal shadow-[0_0_14px_rgba(63,180,198,0.5)]" transition={{ type: 'spring', bounce: 0.2, duration: 0.4 }} />}
            {glyph && <span className="relative font-mono text-[10px] opacity-80">{glyph}</span>}
            <span className="relative">{label}</span>
          </button>
        )
      })}
      {onGaze && <>
      <span className="mx-1 h-4 w-px bg-white/10" />
      <button onClick={() => onGaze(!gaze)} aria-pressed={gaze} title={gaze ? 'Eyes follow the cursor' : 'Eyes stay put'}
        className={cn('flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium transition',
          gaze ? 'bg-teal/15 text-teal ring-1 ring-teal/40' : 'text-muted-foreground hover:text-foreground')}>
        {gaze ? <Eye className="size-3" /> : <EyeOff className="size-3" />} Follow cursor
      </button>
      </>}
    </div>
  )
}

/** Glyph for an emotion name a spec defines, when it matches one of the screen face's. */
export const glyphFor = (name: string) => (isEmotion(name) ? EMOTION_GLYPHS[name] : undefined)

/** Per-action-unit sliders for a mechanical face (FACS). */
export function ActionUnitSliders({ units, values, onChange }: {
  units: { au: number; name: string }[]
  values: Record<string, number>
  onChange: (au: string, v: number) => void
}) {
  return (
    <div className="grid grid-cols-1 gap-y-1.5">
      {units.map(u => {
        const key = String(u.au)
        const v = values[key] ?? 0
        return (
          <label key={key} className="flex items-center gap-2 text-[11px]">
            <span className="w-9 shrink-0 font-mono text-teal">AU{u.au}</span>
            <span className="w-28 shrink-0 truncate text-muted-foreground" title={u.name}>{u.name}</span>
            <Slider className="min-w-20 flex-1" min={0} max={100} step={1} value={[Math.round(v * 100)]}
              onValueChange={([n]) => onChange(key, n / 100)} aria-label={`AU${u.au} ${u.name}`} />
            <span className="w-8 shrink-0 text-right font-mono tabular-nums text-muted-foreground">{v.toFixed(2)}</span>
          </label>
        )
      })}
    </div>
  )
}

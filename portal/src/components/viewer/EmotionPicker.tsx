import { motion } from 'motion/react'
import { Eye, EyeOff } from 'lucide-react'
import { cn } from '@/lib/utils'
import { EMOTIONS, EMOTION_GLYPHS, EMOTION_LABELS, type Emotion } from './faceEmotions'

/** Emotion chips for the robot's screen face, plus the follow-the-cursor toggle. */
export function EmotionPicker({ value, onChange, gaze, onGaze, layoutId = 'emotion-pick', className }: {
  value: Emotion
  onChange: (e: Emotion) => void
  gaze: boolean
  onGaze: (g: boolean) => void
  layoutId?: string
  className?: string
}) {
  return (
    <div className={cn('flex flex-wrap items-center gap-1', className)} role="radiogroup" aria-label="Face emotion">
      {EMOTIONS.map(e => {
        const active = e === value
        return (
          <button key={e} role="radio" aria-checked={active} onClick={() => onChange(e)} title={EMOTION_LABELS[e]}
            className={cn('relative flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium transition',
              active ? 'text-ink' : 'text-muted-foreground hover:bg-white/[0.06] hover:text-foreground')}>
            {active && <motion.span layoutId={layoutId} className="absolute inset-0 rounded-full bg-gradient-to-r from-teal-deep to-teal shadow-[0_0_14px_rgba(63,180,198,0.5)]" transition={{ type: 'spring', bounce: 0.2, duration: 0.4 }} />}
            <span className="relative font-mono text-[10px] opacity-80">{EMOTION_GLYPHS[e]}</span>
            <span className="relative">{EMOTION_LABELS[e]}</span>
          </button>
        )
      })}
      <span className="mx-1 h-4 w-px bg-white/10" />
      <button onClick={() => onGaze(!gaze)} aria-pressed={gaze} title={gaze ? 'Eyes follow the cursor' : 'Eyes stay put'}
        className={cn('flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium transition',
          gaze ? 'bg-teal/15 text-teal ring-1 ring-teal/40' : 'text-muted-foreground hover:text-foreground')}>
        {gaze ? <Eye className="size-3" /> : <EyeOff className="size-3" />} Follow cursor
      </button>
    </div>
  )
}

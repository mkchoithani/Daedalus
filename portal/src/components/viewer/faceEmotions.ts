// Emotions for the robot's screen face: the shared vocabulary between the 3D face (EmotionFace.tsx),
// the pickers and, later, real robot state. No three.js here, so the page can import it cheaply.

import type { RobotSpec } from '@/data/robots'

export const EMOTIONS = ['neutral', 'happy', 'sad', 'surprised', 'angry', 'thinking', 'sleepy'] as const
export type Emotion = (typeof EMOTIONS)[number]

export const EMOTION_LABELS: Record<Emotion, string> = {
  neutral: 'Neutral', happy: 'Happy', sad: 'Sad', surprised: 'Surprised', angry: 'Angry', thinking: 'Thinking', sleepy: 'Sleepy',
}
export const EMOTION_GLYPHS: Record<Emotion, string> = {
  neutral: '•‿•', happy: '^‿^', sad: '•︵•', surprised: 'o_o', angry: '>_<', thinking: '•_•…', sleepy: '-_-z',
}

export const isEmotion = (v: unknown): v is Emotion => typeof v === 'string' && (EMOTIONS as readonly string[]).includes(v)

/**
 * Everything the face drawing needs, all numbers so emotions can blend smoothly.
 * Ranges are roughly 0…1 (or -1…1 where a sign matters).
 */
export interface FaceParams {
  eyeOpen: number // 0 closed … 1 open
  eyeSmile: number // 0 round eyes … 1 happy arcs (^ ^)
  eyeScale: number // size multiplier (surprised > 1)
  lidAngle: number // -1 sad (outer corners down) … +1 angry (inner corners down)
  lidLevel: number // how far the lids come down, 0 … 1
  mouthCurve: number // -1 frown … +1 smile
  mouthOpen: number // 0 closed … 1 wide open
  mouthWidth: number // share of the face width
  mouthX: number // sideways offset of the mouth, -1 … 1
  lookX: number // gaze offset, -1 … 1
  lookY: number // gaze offset, -1 (down) … 1 (up)
  dots: number // "thinking" ellipsis, 0 … 1
  zzz: number // "sleepy" floating z's, 0 … 1
}

export const EMOTION_PARAMS: Record<Emotion, FaceParams> = {
  neutral: { eyeOpen: 1, eyeSmile: 0, eyeScale: 1, lidAngle: 0, lidLevel: 0, mouthCurve: 0.25, mouthOpen: 0, mouthWidth: 0.34, mouthX: 0, lookX: 0, lookY: 0, dots: 0, zzz: 0 },
  happy: { eyeOpen: 1, eyeSmile: 1, eyeScale: 1.05, lidAngle: 0, lidLevel: 0, mouthCurve: 1, mouthOpen: 0.35, mouthWidth: 0.42, mouthX: 0, lookX: 0, lookY: 0.1, dots: 0, zzz: 0 },
  sad: { eyeOpen: 0.85, eyeSmile: 0, eyeScale: 0.95, lidAngle: -1, lidLevel: 0.38, mouthCurve: -0.85, mouthOpen: 0, mouthWidth: 0.3, mouthX: 0, lookX: 0, lookY: -0.45, dots: 0, zzz: 0 },
  surprised: { eyeOpen: 1, eyeSmile: 0, eyeScale: 1.3, lidAngle: 0, lidLevel: 0, mouthCurve: 0, mouthOpen: 1, mouthWidth: 0.16, mouthX: 0, lookX: 0, lookY: 0.15, dots: 0, zzz: 0 },
  angry: { eyeOpen: 0.9, eyeSmile: 0, eyeScale: 0.95, lidAngle: 1, lidLevel: 0.48, mouthCurve: -0.55, mouthOpen: 0.08, mouthWidth: 0.36, mouthX: 0, lookX: 0, lookY: 0, dots: 0, zzz: 0 },
  thinking: { eyeOpen: 0.9, eyeSmile: 0, eyeScale: 0.9, lidAngle: 0, lidLevel: 0.25, mouthCurve: -0.1, mouthOpen: 0, mouthWidth: 0.18, mouthX: 0.35, lookX: 0.6, lookY: 0.55, dots: 1, zzz: 0 },
  sleepy: { eyeOpen: 0.1, eyeSmile: 0, eyeScale: 1, lidAngle: -0.2, lidLevel: 0, mouthCurve: 0.1, mouthOpen: 0.05, mouthWidth: 0.2, mouthX: 0, lookX: 0, lookY: -0.3, dots: 0, zzz: 1 },
}

/** The part that carries the face: the spec's `display_face`, or (until that part exists) a preview on a humanoid's head. */
export interface FaceHost {
  label: string
  /** True when the face is a stand-in drawn on the head, not on a real display part. */
  preview: boolean
  /** Visible screen size from the spec, mm, when it gives one. */
  sizeMm: [number, number] | null
}

export function faceHostFor(spec: RobotSpec | null): FaceHost | null {
  if (!spec) return null
  // Wave 3 contract: expressions.screen names the part and its visible size.
  const screen = spec.expressions?.screen
  if (screen?.part && spec.parts.some(p => p.label === screen.part)) {
    return { label: screen.part, preview: false, sizeMm: screen.width_mm && screen.height_mm ? [screen.width_mm, screen.height_mm] : null }
  }
  const display = spec.parts.find(p => p.label === 'display_face')
  if (display) return { label: display.label, preview: false, sizeMm: displaySizeMm(display as unknown as Record<string, unknown>) }
  const head = spec.parts.find(p => p.label === 'head')
  if (spec.morphology === 'humanoid' && head) return { label: head.label, preview: true, sizeMm: null }
  return null
}

/** The display's visible size, whichever way the spec writes it (the field is not in the 0.2 schema yet). */
function displaySizeMm(part: Record<string, unknown>): [number, number] | null {
  const pair = (v: unknown): [number, number] | null =>
    Array.isArray(v) && v.length >= 2 && v.every(n => typeof n === 'number' && n > 0) ? [v[0] as number, v[1] as number] : null
  const obj = (v: unknown) => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : null)
  const d = obj(part.display) ?? obj(part.screen)
  if (d && typeof d.width_mm === 'number' && typeof d.height_mm === 'number') return [d.width_mm, d.height_mm]
  return pair(part.screen_mm) ?? pair(part.display_mm) ?? pair(d?.size_mm) ?? pair(d?.visible_mm) ?? null
}

// Mechanical faces (Wave 3, FACS): emotions are mixes of action units (AUs); each AU moves joints.
// Pure data in, joint positions out, so the same mapping can later drive the real robot.

import type { RobotSpec } from './robots'

export type AuValues = Record<string, number> // AU number (as string) -> intensity 0..1
export type JointPose = Record<string, number> // joint name -> position (deg for revolute, mm for prismatic)

export const hasMechanicalFace = (spec: RobotSpec | null) => !!spec?.expressions?.action_units?.length

export function actionUnits(spec: RobotSpec) {
  return [...(spec.expressions?.action_units ?? [])].sort((a, b) => a.au - b.au)
}

export function emotionNames(spec: RobotSpec): string[] {
  return Object.keys(spec.expressions?.emotions ?? {})
}

/** AU intensities for one emotion: every AU of the face, 0 unless the emotion uses it. */
export function auForEmotion(spec: RobotSpec, emotion: string): AuValues {
  const mix = spec.expressions?.emotions?.[emotion] ?? {}
  const out: AuValues = {}
  for (const a of actionUnits(spec)) out[String(a.au)] = clamp01(mix[String(a.au)] ?? 0)
  return out
}

/**
 * Joint positions for a set of AU intensities: contributions add up, are clamped to the joint's limits,
 * and coupled joints (`mimic`) follow their leader.
 */
export function poseFromAus(spec: RobotSpec, aus: AuValues): JointPose {
  const pose: JointPose = {}
  for (const a of spec.expressions?.action_units ?? []) {
    const w = clamp01(aus[String(a.au)] ?? 0)
    if (!w) continue
    for (const d of a.drives) pose[d.joint] = (pose[d.joint] ?? 0) + w * d.at_full
  }
  return withLimitsAndMimics(spec, pose)
}

export function withLimitsAndMimics(spec: RobotSpec, pose: JointPose): JointPose {
  const out: JointPose = {}
  for (const j of spec.joints) {
    if (j.type === 'fixed') continue
    let v = pose[j.name]
    if (j.mimic) {
      const lead = pose[j.mimic.joint]
      if (lead !== undefined) v = j.mimic.ratio * lead + (j.mimic.offset ?? 0)
    }
    if (v === undefined) continue
    const lim = j.type === 'prismatic' ? j.limits_mm ?? j.limits_deg : j.limits_deg
    if (lim) v = Math.min(Math.max(v, lim[0]), lim[1])
    out[j.name] = v
  }
  return out
}

const clamp01 = (v: number) => Math.min(Math.max(v, 0), 1)

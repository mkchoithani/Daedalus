// Sizing reports from the actuator sizing engine (engine/sizing/out/<id>.sizing.json), imported at build time.
// Format: `daedalus-sizing` 1.0 (engine/sizing/sizing-report.schema.json); the pre-1.0 layout is still read.
// This is the only module that knows the report format; everything else uses `sizingFor()`.
// A robot without a report, or a report with fields missing, falls back to the spec's own numbers.

export type SizingStatus = 'pass' | 'fail' | 'not_sized' | 'no_actuator' | string

export interface JointSizing {
  joint: string
  actuator: string | null
  requiredNm: number | null
  /** Where requiredNm came from: 'envelope' (worst pose of the sweep), 'realistic' (task poses) or 'mujoco'. */
  requiredSource: string | null
  /** The pose that sets requiredNm, e.g. 'single_leg_knee30_left@cop_left_edge'. */
  worstPose: string | null
  capacityNm: number | null
  capacityBasis: string | null
  margin: number | null
  status: SizingStatus | null
  /** Catalog id the engine recommends, and its plain-language reason. */
  recommendedId: string | null
  reason: string | null
  note: string | null
}

export interface RobotSizing {
  robot: string
  formatVersion: string | null
  basis: string | null // 'rated' or 'peak'
  requiredFrom: string | null // 'envelope' | 'realistic'
  posesEvaluated: number | null
  stances: string[]
  totalMassKg: number | null
  warnings: string[]
  failing: string[]
  joints: Map<string, JointSizing>
}

type Raw = Record<string, unknown>

const modules = import.meta.glob<Raw>('../../../engine/sizing/out/*.sizing.json', { eager: true, import: 'default' })

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : null)
const str = (v: unknown) => (typeof v === 'string' && v.length > 0 ? v : null)
const obj = (v: unknown) => (v && typeof v === 'object' && !Array.isArray(v) ? (v as Raw) : null)
const strs = (v: unknown) => (Array.isArray(v) ? v.filter((s): s is string => typeof s === 'string') : [])

function parseJoint(j: Raw): JointSizing | null {
  const name = str(j.joint) ?? str(j.name)
  if (!name) return null
  const cap = obj(j.capacity) // 1.0: {rated_nm, peak_nm, basis, value_nm, verified}
  const rec = obj(j.recommended) // 1.0: {id, reason, covers_envelope, envelope_option}
  const source = str(j.required_source)
  const fromBlock = obj(source === 'realistic' ? j.realistic : j.envelope)
  return {
    joint: name,
    actuator: str(j.actuator),
    requiredNm: num(j.required_torque_nm),
    requiredSource: source ?? str(j.method),
    worstPose: str(fromBlock?.pose) ?? str(j.worst_pose),
    capacityNm: num(cap?.value_nm) ?? num(j.capacity_nm),
    capacityBasis: str(cap?.basis) ?? str(j.capacity_basis),
    margin: num(j.margin),
    status: str(j.status),
    recommendedId: str(rec?.id) ?? str(j.suggestion),
    reason: str(rec?.reason),
    note: str(j.note),
  }
}

function parse(raw: Raw, fileId: string): RobotSizing | null {
  if (!obj(raw) || !Array.isArray(raw.joints)) return null
  const joints = new Map<string, JointSizing>()
  for (const j of raw.joints) {
    const js = obj(j) && parseJoint(j as Raw)
    if (js) joints.set(js.joint, js)
  }
  const settings = obj(raw.settings)
  const mass = obj(raw.mass)
  const envelope = obj(raw.envelope)
  const summary = obj(raw.summary)
  return {
    robot: str(raw.robot) ?? fileId,
    formatVersion: str(raw.format_version),
    basis: str(settings?.basis) ?? str(raw.basis),
    requiredFrom: str(settings?.required_from) ?? [...joints.values()].find(j => j.requiredSource)?.requiredSource ?? null,
    posesEvaluated: num(envelope?.poses_evaluated) ?? num(raw.poses_evaluated),
    stances: strs(envelope?.stances).length ? strs(envelope?.stances) : strs(raw.stances),
    totalMassKg: num(mass?.used_kg) ?? num(raw.total_mass_kg),
    warnings: strs(raw.warnings),
    failing: strs(summary?.failing_joints),
    joints,
  }
}

const REPORTS = new Map<string, RobotSizing>()
for (const [path, raw] of Object.entries(modules)) {
  const fileId = path.split('/').pop()!.replace(/\.sizing\.json$/, '')
  const report = parse(raw, fileId)
  if (report) REPORTS.set(report.robot, report)
}

/** The sizing report for a robot id, or null if the sizing engine hasn't sized it yet. */
export const sizingFor = (robotId: string): RobotSizing | null => REPORTS.get(robotId) ?? null

/** One line for people: how the numbers were made, e.g. "task poses · 200,002 poses on foot_left, foot_right · rated torque". */
export function sizingMethodLine(s: RobotSizing): string {
  const how = s.requiredFrom === 'realistic' ? 'realistic task poses' : s.requiredFrom === 'mujoco' ? 'MuJoCo inverse dynamics' : 'worst pose of a full sweep'
  const poses = s.posesEvaluated ? `${s.posesEvaluated.toLocaleString('en-US')} poses` : null
  const stance = s.stances.length ? `standing on ${s.stances.map(x => x.replace(/_/g, ' ')).join(' / ')}` : null
  return [how, poses, stance, `${s.basis ?? 'rated'} torque`].filter(Boolean).join(' · ')
}

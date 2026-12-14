// Sizing reports from the actuator sizing engine (engine/sizing/out/<id>.sizing.json), imported at build time.
// This is the only module that knows the report format; everything else uses `sizingFor()`.
// A robot without a report, or a report with fields missing, falls back to the spec's own numbers.

export type SizingStatus = 'pass' | 'fail' | 'not_sized' | string

export interface JointSizing {
  joint: string
  requiredNm: number | null
  capacityNm: number | null
  margin: number | null
  status: SizingStatus | null
  suggestion: string | null
  note: string | null
}

export interface RobotSizing {
  robot: string
  basis: string | null // 'rated' or 'peak'
  method: string | null // e.g. 'static_point_mass', 'mujoco'
  posesEvaluated: number | null
  totalMassKg: number | null
  warnings: string[]
  joints: Map<string, JointSizing>
}

type Raw = Record<string, unknown>

const modules = import.meta.glob<Raw>('../../../engine/sizing/out/*.sizing.json', { eager: true, import: 'default' })

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : null)
const str = (v: unknown) => (typeof v === 'string' && v.length > 0 ? v : null)

function parse(raw: Raw, fileId: string): RobotSizing | null {
  if (!raw || typeof raw !== 'object' || !Array.isArray(raw.joints)) return null
  const joints = new Map<string, JointSizing>()
  let method: string | null = null
  for (const j of raw.joints as Raw[]) {
    const name = str(j?.joint) ?? str(j?.name)
    if (!name) continue
    method ??= str(j.method)
    joints.set(name, {
      joint: name,
      requiredNm: num(j.required_torque_nm),
      capacityNm: num(j.capacity_nm),
      margin: num(j.margin),
      status: str(j.status),
      suggestion: str(j.suggestion),
      note: str(j.note),
    })
  }
  return {
    robot: str(raw.robot) ?? fileId,
    basis: str(raw.basis),
    method,
    posesEvaluated: num(raw.poses_evaluated),
    totalMassKg: num(raw.total_mass_kg),
    warnings: Array.isArray(raw.warnings) ? raw.warnings.filter((w): w is string => typeof w === 'string') : [],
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

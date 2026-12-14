// Robot specs (spec/robot-spec.schema.json) and the actuator catalog, imported at build time.
// Any spec added to spec/examples/ shows up here without a portal change.

export type ModelLayerId = 'structure' | 'links' | 'actuators' | 'gripper' | 'electronics' | 'sensors' | 'fasteners'
export type Vec3 = [number, number, number]

export interface SpecPart {
  label: string
  name?: string
  layer: ModelLayerId
  side?: 'left' | 'right' | 'center'
  actuator?: string
  cad_fidelity?: 'vendor_step' | 'modelled' | 'proxy'
  printed?: { material?: string; grams?: number; hours?: number }
  explode_dir?: Vec3
}

export interface SpecJoint {
  name: string
  type: 'revolute' | 'prismatic' | 'fixed'
  parent: string
  child: string
  axis: Vec3
  origin_mm: Vec3
  limits_deg?: [number, number]
  actuator?: string
  required_torque_nm?: number
}

export interface RobotSpec {
  spec_version: string
  id: string
  name: string
  morphology: Morphology
  description?: string
  summary?: string
  requirements: {
    task?: string; payload_kg?: number; reach_mm?: number; height_mm?: number; mass_budget_kg?: number
    precision_mm?: number; budget_usd?: number; torque_margin_target?: number
  }
  parts: SpecPart[]
  joints: SpecJoint[]
  assets: { cad_module: string; glb?: string; urdf?: string; mjcf?: string }
}

export interface CatalogActuator {
  id: string; vendor: string; model: string; kind: string
  peak_torque_nm: number; rated_torque_nm?: number; mass_kg: number
  verified: boolean
}

export type Morphology = 'arm' | 'bimanual' | 'biped' | 'humanoid'

const specModules = import.meta.glob<RobotSpec>('../../../spec/examples/*.robot.json', { eager: true, import: 'default' })
const catalogModules = import.meta.glob<{ actuators: CatalogActuator[] }>('../../../actuators/catalog.json', { eager: true, import: 'default' })

export const SPECS: RobotSpec[] = Object.values(specModules)
export const CATALOG: CatalogActuator[] = Object.values(catalogModules)[0]?.actuators ?? []
export const actuatorById = (id?: string) => (id ? CATALOG.find(a => a.id === id) : undefined)
/** Rated (continuous) torque if the catalog has it, else peak. */
export const ratedTorque = (a: CatalogActuator) => a.rated_torque_nm ?? a.peak_torque_nm

/** The four robots the picker offers, in order. A robot is available once its spec exists. */
export interface RobotEntry {
  morphology: Morphology
  label: string
  blurb: string
  spec: RobotSpec | null
  /** Shown until the spec lands, e.g. "coming next". */
  pending: string
}

const ENTRIES: Omit<RobotEntry, 'spec'>[] = [
  { morphology: 'arm', label: 'Arm', blurb: '4-joint tabletop arm', pending: 'in progress' },
  { morphology: 'bimanual', label: 'Two arms', blurb: 'Mirrored arms on a torso mount', pending: 'being built' },
  { morphology: 'biped', label: 'Legs', blurb: 'Pelvis and two 6-joint legs', pending: 'being built' },
  { morphology: 'humanoid', label: 'Humanoid', blurb: 'Legs, torso, two arms and a head', pending: 'coming next' },
]

export const ROBOTS: RobotEntry[] = ENTRIES.map(e => ({
  ...e,
  spec: SPECS.find(s => s.morphology === e.morphology && s.id === e.morphology) ?? SPECS.find(s => s.morphology === e.morphology) ?? null,
}))

/** Public URL of a spec's GLB: `portal/public/models/x.glb` → `/models/x.glb`; falls back to the id. */
export function glbUrl(spec: RobotSpec): string {
  const p = spec.assets.glb?.replace(/^portal\/public\//, '').replace(/^\//, '') ?? `models/${spec.id}.glb`
  return `${import.meta.env.BASE_URL}${p}`
}

export const partName = (p: SpecPart) => p.name ?? humanize(p.label)
export const humanize = (label: string) => label.replace(/_/g, ' ').replace(/^\w/, c => c.toUpperCase())

/** Joint that a part hangs from (the joint whose child it is). */
export const parentJoint = (spec: RobotSpec, label: string) => spec.joints.find(j => j.child === label)

/**
 * The driven joint an actuator body powers. By convention the body is labelled `actuator_<joint>`;
 * otherwise it is the moving joint with the same catalog actuator that shares the body's mount parent.
 */
export function drivenJoint(spec: RobotSpec, part: SpecPart): SpecJoint | undefined {
  const moving = spec.joints.filter(j => j.type !== 'fixed')
  if (part.label.startsWith('actuator_')) {
    const j = moving.find(j => j.name === part.label.slice('actuator_'.length))
    if (j) return j
  }
  if (!part.actuator) return undefined
  const mount = parentJoint(spec, part.label)
  return moving.find(j => j.actuator === part.actuator && mount && j.parent === mount.parent)
    ?? moving.find(j => j.actuator === part.actuator && j.child === part.label)
}

export interface ActuatorRow {
  joint: string
  jointLabel: string
  part: string | null
  motor: string
  requiredNm: number | null
  ratedNm: number | null
  verified: boolean
}

/** One row per actuated joint: the sizing table and the torque-margin colours come from here. */
export function actuatorRows(spec: RobotSpec): ActuatorRow[] {
  const bodies = spec.parts.filter(p => p.layer === 'actuators')
  return spec.joints.filter(j => j.actuator && j.type !== 'fixed').map(j => {
    const cat = actuatorById(j.actuator)
    const body = bodies.find(b => drivenJoint(spec, b)?.name === j.name)
    return {
      joint: j.name,
      jointLabel: humanize(j.name),
      part: body?.label ?? null,
      motor: cat?.model ?? j.actuator!,
      requiredNm: j.required_torque_nm ?? null,
      ratedNm: cat ? ratedTorque(cat) : null,
      verified: cat?.verified ?? false,
    }
  })
}

export const rowMargin = (r: ActuatorRow) => (r.requiredNm && r.ratedNm ? r.ratedNm / r.requiredNm : null)

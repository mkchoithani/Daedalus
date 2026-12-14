import { palette as brand } from '@/lib/palette'

// Part colours, kept in step with the colours in cad/arm.py.
export const PART_COLORS = { structure: '#1C2429', links: '#DCE6EA', motors: '#2BA9BF', gripper: '#A8EDE4' }

export type LayerId = 'structure' | 'links' | 'motors' | 'gripper' | 'reach' | 'waypoints' | 'grid'

export interface LayerDef {
  id: LayerId
  name: string
  kind: 'model' | 'overlay'
  color: string
  description: string
}

export const LAYER_DEFS: LayerDef[] = [
  { id: 'structure', name: 'Structure', kind: 'model', color: PART_COLORS.structure, description: 'Base plate, turntable, shoulder bracket' },
  { id: 'links', name: 'Links', kind: 'model', color: PART_COLORS.links, description: 'Upper link, forearm, wrist link' },
  { id: 'motors', name: 'Motors', kind: 'model', color: PART_COLORS.motors, description: 'One servo per joint' },
  { id: 'gripper', name: 'Gripper', kind: 'model', color: PART_COLORS.gripper, description: 'Palm and two fingers' },
  { id: 'reach', name: 'Reach envelope', kind: 'overlay', color: brand.tealPale, description: 'Where the gripper can get to' },
  { id: 'waypoints', name: 'Waypoints from video', kind: 'overlay', color: brand.warn, description: 'Motion extracted from your video' },
  { id: 'grid', name: 'Workspace grid', kind: 'overlay', color: '#3A4A52', description: '20 mm cells, 100 mm sections' },
]

export interface LayerState { visible: boolean; opacity: number }
export type LayerStates = Record<LayerId, LayerState>

export const initialLayerStates = (): LayerStates =>
  Object.fromEntries(LAYER_DEFS.map(l => [l.id, { visible: true, opacity: 1 }])) as LayerStates

/** Which layer a CAD part (by its label in cad/arm.py) belongs to. */
export function layerOfPart(part: string): LayerId {
  if (part.startsWith('motor_')) return 'motors'
  if (part.startsWith('link_')) return 'links'
  if (part.startsWith('gripper_') || part.startsWith('finger_')) return 'gripper'
  return 'structure'
}

export const PART_LABELS: Record<string, string> = {
  base_plate: 'Base plate', turntable: 'Turntable', shoulder_bracket: 'Shoulder bracket',
  motor_base: 'Base yaw servo', motor_shoulder: 'Shoulder servo', motor_elbow: 'Elbow servo', motor_wrist: 'Wrist servo',
  link_upper: 'Upper link', link_forearm: 'Forearm', link_wrist: 'Wrist link',
  gripper_palm: 'Gripper palm', finger_left: 'Left finger', finger_right: 'Right finger',
}

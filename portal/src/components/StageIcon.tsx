import ChatOutlined from '@mui/icons-material/ChatOutlined'
import Videocam from '@mui/icons-material/Videocam'
import Architecture from '@mui/icons-material/Architecture'
import SettingsSuggest from '@mui/icons-material/SettingsSuggest'
import ViewInAr from '@mui/icons-material/ViewInAr'
import Print from '@mui/icons-material/Print'
import Cable from '@mui/icons-material/Cable'
import Psychology from '@mui/icons-material/Psychology'
import SyncAlt from '@mui/icons-material/SyncAlt'
import RocketLaunch from '@mui/icons-material/RocketLaunch'
import Forum from '@mui/icons-material/Forum'
import PrecisionManufacturing from '@mui/icons-material/PrecisionManufacturing'
import Construction from '@mui/icons-material/Construction'
import ModelTraining from '@mui/icons-material/ModelTraining'
import type { SvgIconProps } from '@mui/material'
import type { GroupId } from '../data/project'

const STAGE_ICONS: Record<string, typeof ChatOutlined> = {
  talk: ChatOutlined, video: Videocam, cad: Architecture, actuators: SettingsSuggest, sim: ViewInAr,
  print: Print, wiring: Cable, policy: Psychology, sim2real: SyncAlt, deploy: RocketLaunch,
}

const GROUP_ICONS: Record<GroupId, typeof ChatOutlined> = {
  understand: Forum, design: PrecisionManufacturing, build: Construction, train: ModelTraining,
}

export function StageIcon({ id, ...p }: { id: string } & SvgIconProps) {
  const I = STAGE_ICONS[id]
  return <I {...p} />
}

export function GroupIcon({ id, ...p }: { id: GroupId } & SvgIconProps) {
  const I = GROUP_ICONS[id]
  return <I {...p} />
}

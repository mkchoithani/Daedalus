import { Box, Stack, Tooltip, Typography } from '@mui/material'
import { alpha } from '@mui/material/styles'
import HowToReg from '@mui/icons-material/HowToReg'
import { useNavigate } from 'react-router-dom'
import { GROUPS, STAGES } from '../data/project'
import { useProject } from '../data/ProjectContext'
import { brand } from '../theme'
import { StageIcon } from './StageIcon'

const statusColor = { done: brand.mint, active: brand.orange, pending: brand.line }

/** The 10 stages as a rail of icons, grouped, with the human checkpoint after each group. */
export default function PipelineRail() {
  const { stageStatus, groupStatus, approved } = useProject()
  const nav = useNavigate()
  return (
    <Stack direction="row" spacing={1.5} sx={{ overflowX: 'auto', pb: 0.5 }}>
      {GROUPS.map(g => {
        const stages = STAGES.filter(s => s.group === g.id)
        const gs = groupStatus(g.id)
        return (
          <Stack key={g.id} direction="row" spacing={1}
            onClick={() => nav(g.path)}
            sx={{ alignItems: 'center', cursor: 'pointer', px: 1.25, py: 0.75, borderRadius: 3, border: `1px solid ${gs === 'active' ? alpha(brand.orange, 0.5) : brand.line}`, bgcolor: gs === 'active' ? alpha(brand.orange, 0.06) : 'transparent', flexShrink: 0 }}>
            <Typography variant="overline" sx={{ color: statusColor[gs] === brand.line ? 'text.secondary' : statusColor[gs], fontSize: 10, mr: 0.5 }}>
              {g.name}
            </Typography>
            {stages.map(s => {
              const st = stageStatus(s.id)
              return (
                <Tooltip key={s.id} title={`${s.name} · ${st}`}>
                  <Box sx={{ width: 30, height: 30, borderRadius: '50%', display: 'grid', placeItems: 'center', border: `1.5px solid ${statusColor[st] === brand.line ? brand.line : statusColor[st]}`, bgcolor: st === 'done' ? alpha(brand.mint, 0.12) : 'transparent' }}>
                    <StageIcon id={s.id} sx={{ fontSize: 16, color: st === 'pending' ? 'text.secondary' : statusColor[st] }} />
                  </Box>
                </Tooltip>
              )
            })}
            <Tooltip title={`Checkpoint: ${g.checkpoint}${approved[g.id] ? ' · approved' : ''}`}>
              <HowToReg sx={{ fontSize: 18, color: approved[g.id] ? brand.mint : gs === 'active' ? brand.orange : 'text.disabled' }} />
            </Tooltip>
          </Stack>
        )
      })}
    </Stack>
  )
}

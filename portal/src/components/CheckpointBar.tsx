import { Button, Paper, Stack, Typography } from '@mui/material'
import { alpha } from '@mui/material/styles'
import HowToReg from '@mui/icons-material/HowToReg'
import CheckCircle from '@mui/icons-material/CheckCircle'
import { GROUPS, type GroupId } from '../data/project'
import { useProject } from '../data/ProjectContext'
import { brand } from '../theme'

/** The human checkpoint at the end of a stage group: the user approves before the pipeline moves on. */
export default function CheckpointBar({ group, detail, blocked }: { group: GroupId; detail: string; blocked?: string }) {
  const { approved, approve, groupStatus } = useProject()
  const g = GROUPS.find(x => x.id === group)!
  const done = approved[group]
  const waiting = groupStatus(group) === 'pending'
  return (
    <Paper sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 2, borderColor: done ? alpha(brand.mint, 0.5) : alpha(brand.orange, 0.4), bgcolor: done ? alpha(brand.mint, 0.05) : alpha(brand.orange, 0.04) }}>
      {done ? <CheckCircle sx={{ color: brand.mint }} /> : <HowToReg sx={{ color: brand.orange }} />}
      <Stack sx={{ flex: 1, minWidth: 0 }}>
        <Typography variant="subtitle2">Checkpoint: {g.checkpoint}</Typography>
        <Typography variant="body2" color="text.secondary">
          {done ? 'Approved. The pipeline has moved on.' : waiting ? 'Waiting for the earlier checkpoints.' : blocked ?? detail}
        </Typography>
      </Stack>
      <Button variant={done ? 'outlined' : 'contained'} color={done ? 'secondary' : 'primary'} disabled={done || waiting} onClick={() => approve(group)}>
        {done ? 'Approved' : 'Approve'}
      </Button>
    </Paper>
  )
}

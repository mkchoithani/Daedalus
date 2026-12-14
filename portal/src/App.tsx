import { AppBar, Avatar, Box, Chip, Drawer, LinearProgress, List, ListItemButton, ListItemIcon, ListItemText, Stack, Toolbar, Typography } from '@mui/material'
import { alpha } from '@mui/material/styles'
import SmartToy from '@mui/icons-material/SmartToy'
import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { GROUPS } from './data/project'
import { useProject } from './data/ProjectContext'
import { brand } from './theme'
import { GroupIcon } from './components/StageIcon'
import PipelineRail from './components/PipelineRail'
import DescribePage from './pages/DescribePage'
import DesignPage from './pages/DesignPage'
import BuildPage from './pages/BuildPage'
import TrainPage from './pages/TrainPage'

const DRAWER = 248
const STATUS_LABEL = { done: 'Done', active: 'Now', pending: 'Next' } as const

export default function App() {
  const { groupStatus, progress } = useProject()
  const nav = useNavigate()
  const { pathname } = useLocation()

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <Drawer variant="permanent" sx={{ width: DRAWER, flexShrink: 0, '& .MuiDrawer-paper': { width: DRAWER, boxSizing: 'border-box', p: 2 } }}>
        <Stack direction="row" spacing={1.25} sx={{ alignItems: 'center', px: 1, mb: 3 }}>
          <Avatar sx={{ bgcolor: 'transparent', border: `2px solid ${brand.orange}`, width: 38, height: 38 }}>
            <SmartToy sx={{ color: brand.orange, fontSize: 20 }} />
          </Avatar>
          <Box>
            <Typography variant="h6" sx={{ lineHeight: 1.1 }}>Daedalus</Typography>
            <Typography variant="caption" color="text.secondary">Robot builder</Typography>
          </Box>
        </Stack>

        <Typography variant="overline" color="text.secondary" sx={{ px: 1 }}>Pipeline</Typography>
        <List dense sx={{ mt: 0.5 }}>
          {GROUPS.map((g, i) => {
            const st = groupStatus(g.id)
            return (
              <ListItemButton key={g.id} selected={pathname.startsWith(g.path)} onClick={() => nav(g.path)} sx={{ mb: 0.5, py: 1 }}>
                <ListItemIcon sx={{ minWidth: 38 }}>
                  <GroupIcon id={g.id} sx={{ color: st === 'pending' ? 'text.secondary' : st === 'done' ? brand.mint : brand.orange }} />
                </ListItemIcon>
                <ListItemText primary={`${i + 1}. ${g.name}`} slotProps={{ primary: { sx: { fontWeight: 600 } } }} />
                <Chip size="small" label={STATUS_LABEL[st]} variant={st === 'active' ? 'filled' : 'outlined'}
                  color={st === 'done' ? 'secondary' : st === 'active' ? 'primary' : 'default'} sx={{ height: 20, fontSize: 11 }} />
              </ListItemButton>
            )
          })}
        </List>

        <Box sx={{ mt: 'auto', p: 1.5, borderRadius: 3, border: `1px dashed ${brand.line}` }}>
          <Typography variant="caption" color="text.secondary">
            Demo build: the pipeline runs on sample data. The 3D arm comes from the project's CAD model (cad/arm.py).
          </Typography>
        </Box>
      </Drawer>

      <Box sx={{ flex: 1, minWidth: 0 }}>
        <AppBar position="sticky" color="transparent">
          <Toolbar sx={{ gap: 2, minHeight: 64 }}>
            <Box sx={{ flex: 1, minWidth: 0 }}>
              <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>Bench sorting arm</Typography>
              <Typography variant="caption" color="text.secondary">Project · tabletop arm, 4 joints + gripper</Typography>
            </Box>
            <Chip label="Demo data" size="small" sx={{ bgcolor: alpha(brand.amber, 0.12), color: brand.amber }} />
            <Box sx={{ width: 180 }}>
              <Typography variant="caption" color="text.secondary">{Math.round(progress * 100)}% of stages done</Typography>
              <LinearProgress variant="determinate" value={progress * 100} sx={{ height: 6, borderRadius: 3, bgcolor: brand.line }} />
            </Box>
          </Toolbar>
        </AppBar>

        <Box sx={{ p: 3, display: 'flex', flexDirection: 'column', gap: 2.5 }}>
          <PipelineRail />
          <Routes>
            <Route path="/" element={<Navigate to="/design" replace />} />
            <Route path="/describe" element={<DescribePage />} />
            <Route path="/design" element={<DesignPage />} />
            <Route path="/build" element={<BuildPage />} />
            <Route path="/train" element={<TrainPage />} />
            <Route path="*" element={<Navigate to="/design" replace />} />
          </Routes>
        </Box>
      </Box>
    </Box>
  )
}

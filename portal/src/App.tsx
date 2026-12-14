import { Box, Drawer, LinearProgress, List, ListItemButton, ListItemIcon, ListItemText, Stack, Typography } from '@mui/material'
import { alpha } from '@mui/material/styles'
import SmartToy from '@mui/icons-material/SmartToy'
import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { GROUPS } from './data/project'
import { useProject } from './data/ProjectContext'
import { brand, DISPLAY_FONT } from './theme'
import { GroupIcon } from './components/StageIcon'
import { GlowBadge } from './components/ui'
import PipelineRail from './components/PipelineRail'
import DescribePage from './pages/DescribePage'
import DesignPage from './pages/DesignPage'
import BuildPage from './pages/BuildPage'
import TrainPage from './pages/TrainPage'

const DRAWER = 240
const STATUS_LABEL = { done: 'Done', active: 'Now', pending: 'Next' } as const

export default function App() {
  const { groupStatus, progress } = useProject()
  const nav = useNavigate()
  const { pathname } = useLocation()

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <Drawer variant="permanent" sx={{ width: DRAWER, flexShrink: 0, '& .MuiDrawer-paper': { width: DRAWER, boxSizing: 'border-box', p: 2 } }}>
        <Stack direction="row" spacing={1.25} sx={{ alignItems: 'center', px: 1, mb: 4, mt: 0.5 }}>
          <Box sx={{ width: 36, height: 36, borderRadius: '10px', display: 'grid', placeItems: 'center', border: `1px solid ${alpha(brand.accent, 0.5)}`, bgcolor: alpha(brand.accent, 0.08), boxShadow: `0 0 20px ${alpha(brand.accent, 0.25)}` }}>
            <SmartToy sx={{ color: brand.accent, fontSize: 20 }} />
          </Box>
          <Typography sx={{ fontFamily: DISPLAY_FONT, fontWeight: 600, fontSize: 20, letterSpacing: '-0.01em' }}>Daedalus</Typography>
        </Stack>

        <Typography variant="overline" color="text.secondary" sx={{ px: 1, fontSize: 11 }}>Pipeline</Typography>
        <List dense sx={{ mt: 0.5 }}>
          {GROUPS.map((g, i) => {
            const st = groupStatus(g.id)
            const color = st === 'pending' ? brand.muted : st === 'done' ? brand.done : brand.accent
            return (
              <ListItemButton key={g.id} selected={pathname.startsWith(g.path)} onClick={() => nav(g.path)} sx={{ mb: 0.5, py: 1 }}>
                <ListItemIcon sx={{ minWidth: 36 }}><GroupIcon id={g.id} sx={{ color, fontSize: 20 }} /></ListItemIcon>
                <ListItemText primary={g.name} secondary={`Step ${i + 1}`}
                  slotProps={{ primary: { sx: { fontFamily: DISPLAY_FONT, fontWeight: 500 } }, secondary: { sx: { fontSize: 11 } } }} />
                <Typography sx={{ fontFamily: DISPLAY_FONT, fontSize: 11, fontWeight: 600, color, letterSpacing: '0.08em', textTransform: 'uppercase' }}>
                  {STATUS_LABEL[st]}
                </Typography>
              </ListItemButton>
            )
          })}
        </List>

        <Box sx={{ mt: 'auto', p: 1.5, borderRadius: 3, border: `1px solid ${brand.line}`, bgcolor: alpha(brand.accent, 0.03) }}>
          <Typography variant="caption" color="text.secondary">
            Demo build on sample data. The 3D arm is the project's CAD model (cad/arm.py).
          </Typography>
        </Box>
      </Drawer>

      <Box sx={{ flex: 1, minWidth: 0 }}>
        {/* Floating glass bar */}
        <Box sx={{ position: 'sticky', top: 12, zIndex: 10, mx: 3, mt: 1.5 }}>
          <Stack direction="row" spacing={2} sx={{ alignItems: 'center', px: 2.5, py: 1.25, borderRadius: 3.5, bgcolor: alpha('#11181C', 0.55), border: `1px solid ${alpha('#ffffff', 0.08)}`, backdropFilter: 'blur(16px) saturate(140%)', boxShadow: '0 10px 30px rgba(0,0,0,0.45)' }}>
            <Box sx={{ flex: 1, minWidth: 0 }}>
              <Typography sx={{ fontFamily: DISPLAY_FONT, fontWeight: 600, fontSize: 16 }}>Bench sorting arm</Typography>
              <Typography variant="caption" color="text.secondary">Tabletop arm · 4 joints + gripper</Typography>
            </Box>
            <GlowBadge color={brand.amber}>Demo data</GlowBadge>
            <Box sx={{ width: 170 }}>
              <Typography variant="caption" color="text.secondary">{Math.round(progress * 100)}% of stages done</Typography>
              <LinearProgress variant="determinate" value={progress * 100} sx={{ height: 4, borderRadius: 2, bgcolor: brand.line }} />
            </Box>
          </Stack>
        </Box>

        <Box sx={{ px: 3, pt: 3, pb: 5, display: 'flex', flexDirection: 'column', gap: 3 }}>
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

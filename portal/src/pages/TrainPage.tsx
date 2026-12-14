import { Box, Chip, Paper, Stack, Step, StepContent, StepLabel, Stepper, Typography } from '@mui/material'
import { alpha } from '@mui/material/styles'
import Memory from '@mui/icons-material/Memory'
import { CALIBRATION_STEPS, TRAINING_CURVE } from '../data/project'
import { useProject } from '../data/ProjectContext'
import CheckpointBar from '../components/CheckpointBar'
import { brand } from '../theme'

/** Small SVG line chart: success rate in randomized simulation vs. training steps. */
function TrainingChart() {
  const W = 640, H = 260, L = 44, R = 16, T = 16, B = 36
  const maxStep = TRAINING_CURVE[TRAINING_CURVE.length - 1].step
  const x = (s: number) => L + (s / maxStep) * (W - L - R)
  const y = (v: number) => T + (1 - v / 100) * (H - T - B)
  const pts = TRAINING_CURVE.map(p => `${x(p.step)},${y(p.success)}`).join(' ')
  const last = TRAINING_CURVE[TRAINING_CURVE.length - 1]
  return (
    <Box component="svg" viewBox={`0 0 ${W} ${H}`} sx={{ width: '100%', height: 'auto', display: 'block' }} role="img"
      aria-label={`Simulated success rate rises to ${last.success}% by ${last.step}k steps`}>
      {[0, 25, 50, 75, 100].map(v => (
        <g key={v}>
          <line x1={L} x2={W - R} y1={y(v)} y2={y(v)} stroke={brand.line} />
          <text x={L - 8} y={y(v) + 4} textAnchor="end" fontSize="11" fill={brand.muted}>{v}%</text>
        </g>
      ))}
      <line x1={L} x2={W - R} y1={y(90)} y2={y(90)} stroke={brand.mint} strokeDasharray="5 5" />
      <text x={W - R} y={y(90) - 6} textAnchor="end" fontSize="11" fill={brand.mint}>90% check</text>
      {TRAINING_CURVE.filter((_, i) => i % 2 === 0).map(p => (
        <text key={p.step} x={x(p.step)} y={H - 12} textAnchor="middle" fontSize="11" fill={brand.muted}>{p.step}k</text>
      ))}
      <polyline points={`${L},${y(0)} ${pts} ${x(maxStep)},${y(0)}`} fill={alpha(brand.orange, 0.1)} stroke="none" />
      <polyline points={pts} fill="none" stroke={brand.orange} strokeWidth="2.5" strokeLinejoin="round" />
      <circle cx={x(last.step)} cy={y(last.success)} r="5" fill={brand.orange} />
    </Box>
  )
}

export default function TrainPage() {
  const { groupStatus } = useProject()
  const locked = groupStatus('train') === 'pending'
  const last = TRAINING_CURVE[TRAINING_CURVE.length - 1]
  return (
    <Stack spacing={2.5}>
      <Box>
        <Typography variant="h4">Train &amp; deploy</Typography>
        <Typography color="text.secondary">Learn the task in simulation, calibrate on your robot, then run it for real.{locked && ' Unlocks after the build checkpoint.'}</Typography>
      </Box>

      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '1.4fr 1fr' }, gap: 2 }}>
        <Paper sx={{ p: 2 }}>
          <Stack sx={{ alignItems: 'center', justifyContent: 'space-between' }} direction="row">
            <Typography variant="subtitle2">Policy training · success in randomized simulation</Typography>
            <Chip size="small" label={`${last.success}% · passes`} sx={{ bgcolor: alpha(brand.mint, 0.15), color: brand.mint }} />
          </Stack>
          <Typography variant="caption" color="text.secondary">Imitation from your video, then reinforcement learning with randomized friction, mass and lighting (sample curve)</Typography>
          <Box sx={{ mt: 1 }}><TrainingChart /></Box>
        </Paper>

        <Stack spacing={2}>
          <Paper sx={{ p: 2, opacity: locked ? 0.6 : 1 }}>
            <Typography variant="subtitle2" sx={{ mb: 1 }}>Sim-to-real calibration</Typography>
            <Stepper orientation="vertical" activeStep={locked ? -1 : 0} nonLinear>
              {CALIBRATION_STEPS.map(s => (
                <Step key={s.name} expanded>
                  <StepLabel>{s.name}</StepLabel>
                  <StepContent><Typography variant="caption" color="text.secondary">{s.detail}</Typography></StepContent>
                </Step>
              ))}
            </Stepper>
          </Paper>
          <Paper sx={{ p: 2, display: 'flex', gap: 1.5, alignItems: 'center' }}>
            <Memory sx={{ color: brand.orange }} />
            <Box>
              <Typography variant="subtitle2">Deploy target</Typography>
              <Typography variant="body2" color="text.secondary">Raspberry Pi 5 · policy exported as ONNX</Typography>
            </Box>
          </Paper>
        </Stack>
      </Box>

      <CheckpointBar group="train" detail="Watch 10 real trial runs, then approve to put the robot to work." />
    </Stack>
  )
}

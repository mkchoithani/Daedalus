import { useState } from 'react'
import { Alert, Box, Chip, Paper, Stack, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material'
import { alpha } from '@mui/material/styles'
import TouchApp from '@mui/icons-material/TouchApp'
import ArmViewer from '../components/ArmViewer'
import LayersPanel from '../components/LayersPanel'
import CheckpointBar from '../components/CheckpointBar'
import { initialLayerStates, layerOfPart, LAYER_DEFS, PART_LABELS, type LayerId, type LayerStates } from '../components/layers'
import { ACTUATORS, HARDWARE_TOTAL, MARGIN_TARGET, margin, marginColor, PRINT_PARTS } from '../data/project'
import { brand } from '../theme'
import { GlowBadge, PageHeader, StatBlock } from '../components/ui'

function Inspector({ part }: { part: string | null }) {
  if (!part) {
    return (
      <Stack spacing={1} sx={{ alignItems: 'center', justifyContent: 'center', height: '100%', color: 'text.secondary', textAlign: 'center', p: 2 }}>
        <TouchApp />
        <Typography variant="body2">Click a part in the 3D view to inspect it.</Typography>
      </Stack>
    )
  }
  const layer = LAYER_DEFS.find(l => l.id === layerOfPart(part))!
  const act = ACTUATORS.find(a => a.part === part)
  const print = PRINT_PARTS.find(p => p.part === part || (part.startsWith('finger_') && p.part === 'finger_left'))
  const rows: [string, string][] = [['CAD label', part], ['Layer', layer.name]]
  if (act) rows.push(['Joint', act.joint], ['Motor', act.motor], ['Needs', `${act.requiredNm.toFixed(2)} N·m`], ['Rated', `${act.ratedNm.toFixed(2)} N·m`])
  if (print) rows.push(['Printed', `${print.grams} g PLA · ${print.hours} h`])
  return (
    <Box sx={{ p: 2 }}>
      <Typography variant="overline" color="text.secondary">Selected part</Typography>
      <Typography variant="h6" sx={{ mb: 1.5 }}>{PART_LABELS[part]}</Typography>
      {act && (
        <Chip size="small" sx={{ mb: 1.5, bgcolor: alpha(marginColor(margin(act)), 0.15), color: marginColor(margin(act)) }}
          label={`Torque margin ${margin(act).toFixed(2)}×`} />
      )}
      <Table size="small">
        <TableBody>
          {rows.map(([k, v]) => (
            <TableRow key={k}>
              <TableCell sx={{ color: 'text.secondary', pl: 0, width: 80 }}>{k}</TableCell>
              <TableCell sx={{ pr: 0, fontFamily: k === 'CAD label' ? 'monospace' : undefined }}>{v}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Box>
  )
}

export default function DesignPage() {
  const [layers, setLayers] = useState<LayerStates>(initialLayerStates)
  const [selected, setSelected] = useState<string | null>(null)
  const [colorByMargin, setColorByMargin] = useState(false)
  const update = (id: LayerId, patch: Partial<LayerStates[LayerId]>) => setLayers(l => ({ ...l, [id]: { ...l[id], ...patch } }))
  const failing = ACTUATORS.filter(a => margin(a) < MARGIN_TARGET)
  const worst = Math.min(...ACTUATORS.map(margin))

  return (
    <Stack spacing={2.5}>
      <PageHeader eyebrow="Step 2 · Design & simulate" title="Design" subtitle="Arm template sized from your spec, motors matched by simulated torque. Toggle layers to inspect it." />

      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: 'repeat(2, 1fr)', md: 'repeat(5, 1fr)' }, gap: 3 }}>
        <StatBlock value="400" unit="mm" label="Reach from the shoulder" />
        <StatBlock value="0.25" unit="kg" label="Payload" />
        <StatBlock value="4+1" unit="DOF" label="Joints + gripper" />
        <StatBlock value={`$${HARDWARE_TOTAL}`} label="Estimated hardware cost" />
        <StatBlock value={worst.toFixed(2)} unit="×" label={`Lowest torque margin (target ${MARGIN_TARGET}×)`} tone={marginColor(worst)} />
      </Box>

      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '270px 1fr 280px' }, gap: 2, height: { lg: 560 } }}>
        <LayersPanel layers={layers} onChange={update} colorByMargin={colorByMargin} onColorByMargin={setColorByMargin} />
        <Paper sx={{ overflow: 'hidden', position: 'relative', minHeight: 420 }}>
          <ArmViewer layers={layers} selected={selected} onSelect={setSelected} colorByMargin={colorByMargin} />
          <Stack direction="row" spacing={1} sx={{ position: 'absolute', left: 12, top: 12, pointerEvents: 'none' }}>
            <GlowBadge>Template · 4-joint arm</GlowBadge>
          </Stack>
          <Typography variant="caption" color="text.secondary" sx={{ position: 'absolute', right: 12, bottom: 10, pointerEvents: 'none' }}>
            Drag to orbit · scroll to zoom · click a part
          </Typography>
        </Paper>
        <Paper sx={{ overflowY: 'auto' }}><Inspector part={selected} /></Paper>
      </Box>

      <Paper sx={{ p: 2 }}>
        <Stack direction="row" sx={{ alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
          <Typography variant="subtitle2">Actuators</Typography>
          <Typography variant="caption" color="text.secondary">Check: every motor needs ≥ {MARGIN_TARGET}× the torque the simulated motion demands</Typography>
        </Stack>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Joint</TableCell><TableCell>Motor</TableCell>
              <TableCell align="right">Needs (N·m)</TableCell><TableCell align="right">Rated (N·m)</TableCell><TableCell align="right">Margin</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {ACTUATORS.map(a => {
              const m = margin(a)
              return (
                <TableRow key={a.joint} hover selected={a.part === selected} onClick={() => a.part && setSelected(a.part)} sx={{ cursor: a.part ? 'pointer' : 'default' }}>
                  <TableCell>{a.joint}</TableCell>
                  <TableCell>{a.motor}</TableCell>
                  <TableCell align="right">{a.requiredNm.toFixed(2)}</TableCell>
                  <TableCell align="right">{a.ratedNm.toFixed(2)}</TableCell>
                  <TableCell align="right">
                    <Chip size="small" label={`${m.toFixed(2)}×`} sx={{ bgcolor: alpha(marginColor(m), 0.15), color: marginColor(m), minWidth: 64 }} />
                  </TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
        {failing.length > 0 && (
          <Alert severity="warning" variant="outlined" sx={{ mt: 2 }}>
            {failing.map(a => `${a.joint}: ${margin(a).toFixed(2)}× is below the ${MARGIN_TARGET}× target.`).join(' ')} Suggested fix: a 35 kg·cm servo on the shoulder (+$6).
          </Alert>
        )}
      </Paper>

      <CheckpointBar group="design" detail={`Review the arm, the motors and the estimated hardware cost of $${HARDWARE_TOTAL}, then approve to generate the print kit.`} />
    </Stack>
  )
}

import { useState } from 'react'
import { Box, Button, Checkbox, List, ListItem, ListItemButton, ListItemIcon, ListItemText, Paper, Stack, Table, TableBody, TableCell, TableFooter, TableHead, TableRow, Typography } from '@mui/material'
import Download from '@mui/icons-material/Download'
import ViewInAr from '@mui/icons-material/ViewInAr'
import { HARDWARE, HARDWARE_TOTAL, PRINT_PARTS, WIRING_STEPS } from '../data/project'
import CheckpointBar from '../components/CheckpointBar'
import { useProject } from '../data/ProjectContext'

export default function BuildPage() {
  const { groupStatus } = useProject()
  const [done, setDone] = useState<boolean[]>(WIRING_STEPS.map(() => false))
  const grams = PRINT_PARTS.reduce((s, p) => s + p.grams * p.qty, 0)
  const hours = PRINT_PARTS.reduce((s, p) => s + p.hours * p.qty, 0)
  const locked = groupStatus('build') === 'pending'

  return (
    <Stack spacing={2.5}>
      <Box>
        <Typography variant="h4">Build</Typography>
        <Typography color="text.secondary">Print files, parts list and wiring for your arm.{locked && ' Unlocks when the design is approved.'}</Typography>
      </Box>

      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '1.2fr 1fr' }, gap: 2, opacity: locked ? 0.55 : 1 }}>
        <Paper sx={{ p: 2 }}>
          <Stack direction="row" sx={{ alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
            <Typography variant="subtitle2">Print kit</Typography>
            <Button size="small" startIcon={<ViewInAr />} href="/models/arm.glb" download>Download arm.glb</Button>
          </Stack>
          <Table size="small">
            <TableHead>
              <TableRow><TableCell>Part</TableCell><TableCell>File</TableCell><TableCell align="right">Qty</TableCell><TableCell align="right">PLA (g)</TableCell><TableCell align="right">Time (h)</TableCell></TableRow>
            </TableHead>
            <TableBody>
              {PRINT_PARTS.map(p => (
                <TableRow key={p.part}>
                  <TableCell>{p.label}</TableCell>
                  <TableCell sx={{ fontFamily: 'monospace', fontSize: 12, color: 'text.secondary' }}>{p.part.replace('_left', '')}.3mf</TableCell>
                  <TableCell align="right">{p.qty}</TableCell>
                  <TableCell align="right">{p.grams * p.qty}</TableCell>
                  <TableCell align="right">{(p.hours * p.qty).toFixed(1)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
            <TableFooter>
              <TableRow>
                <TableCell colSpan={3} sx={{ fontWeight: 700 }}>Total</TableCell>
                <TableCell align="right" sx={{ fontWeight: 700 }}>{grams}</TableCell>
                <TableCell align="right" sx={{ fontWeight: 700 }}>{hours.toFixed(1)}</TableCell>
              </TableRow>
            </TableFooter>
          </Table>
          <Button sx={{ mt: 1.5 }} variant="outlined" startIcon={<Download />} disabled>Download 3MF kit (after approval)</Button>
        </Paper>

        <Stack spacing={2}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="subtitle2" sx={{ mb: 1 }}>Parts to buy</Typography>
            <Table size="small">
              <TableBody>
                {HARDWARE.map(h => (
                  <TableRow key={h.item}>
                    <TableCell sx={{ pl: 0 }}>{h.item}</TableCell>
                    <TableCell align="right">× {h.qty}</TableCell>
                    <TableCell align="right" sx={{ pr: 0 }}>${h.qty * h.unitUsd}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
              <TableFooter>
                <TableRow>
                  <TableCell sx={{ pl: 0, fontWeight: 700 }} colSpan={2}>Estimated total</TableCell>
                  <TableCell align="right" sx={{ pr: 0, fontWeight: 700 }}>${HARDWARE_TOTAL}</TableCell>
                </TableRow>
              </TableFooter>
            </Table>
          </Paper>
          <Paper sx={{ p: 2 }}>
            <Typography variant="subtitle2">Wiring</Typography>
            <List dense disablePadding>
              {WIRING_STEPS.map((s, i) => (
                <ListItem key={i} disablePadding>
                  <ListItemButton disabled={locked} onClick={() => setDone(d => d.map((v, j) => (j === i ? !v : v)))} sx={{ px: 0.5 }}>
                    <ListItemIcon sx={{ minWidth: 34 }}><Checkbox edge="start" size="small" checked={done[i]} tabIndex={-1} disableRipple /></ListItemIcon>
                    <ListItemText primary={s} slotProps={{ primary: { variant: 'body2', sx: { textDecoration: done[i] ? 'line-through' : 'none' } } }} />
                  </ListItemButton>
                </ListItem>
              ))}
            </List>
          </Paper>
        </Stack>
      </Box>

      <CheckpointBar group="build" detail="Print, assemble and wire the arm, then run the calibration script on the Train page." />
    </Stack>
  )
}

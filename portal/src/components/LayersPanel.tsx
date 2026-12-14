import { Box, Divider, FormControlLabel, IconButton, Paper, Slider, Stack, Switch, Tooltip, Typography } from '@mui/material'
import Layers from '@mui/icons-material/Layers'
import Visibility from '@mui/icons-material/Visibility'
import VisibilityOff from '@mui/icons-material/VisibilityOff'
import { LAYER_DEFS, type LayerDef, type LayerId, type LayerStates } from './layers'

interface Props {
  layers: LayerStates
  onChange: (id: LayerId, patch: Partial<LayerStates[LayerId]>) => void
  colorByMargin: boolean
  onColorByMargin: (v: boolean) => void
}

function LayerRow({ def, layers, onChange }: { def: LayerDef } & Pick<Props, 'layers' | 'onChange'>) {
  const s = layers[def.id]
  return (
    <Box sx={{ py: 1 }}>
      <Stack sx={{ alignItems: 'center' }} direction="row" spacing={1.25}>
        <Box sx={{ width: 12, height: 12, borderRadius: '4px', bgcolor: def.color, border: '1px solid rgba(255,255,255,0.15)', flexShrink: 0 }} />
        <Box sx={{ flex: 1, minWidth: 0 }}>
          <Typography variant="body2" sx={{ fontWeight: 600, opacity: s.visible ? 1 : 0.5 }}>{def.name}</Typography>
          <Typography variant="caption" color="text.secondary" noWrap component="div">{def.description}</Typography>
        </Box>
        <Tooltip title={s.visible ? 'Hide layer' : 'Show layer'}>
          <IconButton size="small" onClick={() => onChange(def.id, { visible: !s.visible })} aria-label={`toggle ${def.name}`}>
            {s.visible ? <Visibility fontSize="small" /> : <VisibilityOff fontSize="small" color="disabled" />}
          </IconButton>
        </Tooltip>
      </Stack>
      <Slider size="small" value={Math.round(s.opacity * 100)} min={10} max={100} disabled={!s.visible}
        onChange={(_, v) => onChange(def.id, { opacity: (v as number) / 100 })}
        aria-label={`${def.name} opacity`} valueLabelDisplay="auto" valueLabelFormat={v => `${v}%`}
        sx={{ ml: 3.25, width: 'calc(100% - 26px)', py: 0.5 }} />
    </Box>
  )
}

export default function LayersPanel({ layers, onChange, colorByMargin, onColorByMargin }: Props) {
  return (
    <Paper sx={{ p: 2, height: '100%', overflowY: 'auto' }}>
      <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 1 }}>
        <Layers fontSize="small" color="primary" />
        <Typography variant="subtitle2">Layers</Typography>
      </Stack>
      <Typography variant="overline" color="text.secondary">Model</Typography>
      {LAYER_DEFS.filter(d => d.kind === 'model').map(d => <LayerRow key={d.id} def={d} layers={layers} onChange={onChange} />)}
      <Divider sx={{ my: 1 }} />
      <Typography variant="overline" color="text.secondary">Overlays</Typography>
      {LAYER_DEFS.filter(d => d.kind === 'overlay').map(d => <LayerRow key={d.id} def={d} layers={layers} onChange={onChange} />)}
      <Divider sx={{ my: 1 }} />
      <FormControlLabel control={<Switch checked={colorByMargin} onChange={e => onColorByMargin(e.target.checked)} />}
        label={<Typography variant="body2">Colour motors by torque margin</Typography>} />
    </Paper>
  )
}

import { useEffect, useRef, useState } from 'react'
import { Avatar, Box, Button, IconButton, Paper, Stack, TextField, Typography } from '@mui/material'
import { alpha } from '@mui/material/styles'
import Send from '@mui/icons-material/Send'
import SmartToy from '@mui/icons-material/SmartToy'
import Person from '@mui/icons-material/Person'
import CloudUpload from '@mui/icons-material/CloudUpload'
import Videocam from '@mui/icons-material/Videocam'
import { ASSISTANT_FOLLOWUPS } from '../data/project'
import { useProject } from '../data/ProjectContext'
import CheckpointBar from '../components/CheckpointBar'
import { brand } from '../theme'

function Chat() {
  const { chat, setChat } = useProject()
  const [draft, setDraft] = useState('')
  const end = useRef<HTMLDivElement>(null)
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }) }, [chat])

  const send = () => {
    const text = draft.trim()
    if (!text) return
    const reply = ASSISTANT_FOLLOWUPS[chat.filter(m => m.from === 'user').length % ASSISTANT_FOLLOWUPS.length]
    setChat([...chat, { from: 'user', text }, { from: 'assistant', text: reply }])
    setDraft('')
  }

  return (
    <Paper sx={{ display: 'flex', flexDirection: 'column', height: 560 }}>
      <Box sx={{ px: 2, py: 1.5, borderBottom: `1px solid ${brand.line}` }}>
        <Typography variant="subtitle2">Describe your robot</Typography>
        <Typography variant="caption" color="text.secondary">The AI interview turns your words into a spec</Typography>
      </Box>
      <Stack spacing={1.5} sx={{ flex: 1, overflowY: 'auto', p: 2 }}>
        {chat.map((m, i) => {
          const mine = m.from === 'user'
          return (
            <Stack sx={{ alignItems: 'flex-start' }} key={i} direction={mine ? 'row-reverse' : 'row'} spacing={1}>
              <Avatar sx={{ width: 28, height: 28, bgcolor: mine ? alpha(brand.mint, 0.18) : alpha(brand.orange, 0.18) }}>
                {mine ? <Person sx={{ fontSize: 16, color: brand.mint }} /> : <SmartToy sx={{ fontSize: 16, color: brand.orange }} />}
              </Avatar>
              <Box sx={{ maxWidth: '78%', px: 1.75, py: 1.1, borderRadius: 3, bgcolor: mine ? alpha(brand.mint, 0.1) : brand.cardRaised, border: `1px solid ${mine ? alpha(brand.mint, 0.25) : brand.line}` }}>
                <Typography variant="body2">{m.text}</Typography>
              </Box>
            </Stack>
          )
        })}
        <div ref={end} />
      </Stack>
      <Stack direction="row" spacing={1} sx={{ p: 1.5, borderTop: `1px solid ${brand.line}` }}>
        <TextField fullWidth size="small" placeholder="Describe what the robot should do…" value={draft}
          onChange={e => setDraft(e.target.value)} onKeyDown={e => { if (e.key === 'Enter') send() }} />
        <IconButton color="primary" onClick={send} aria-label="send"><Send /></IconButton>
      </Stack>
    </Paper>
  )
}

function SpecCard() {
  const { spec } = useProject()
  return (
    <Paper sx={{ p: 2 }}>
      <Stack direction="row" sx={{ alignItems: 'baseline', justifyContent: 'space-between', mb: 1 }}>
        <Typography variant="subtitle2">Robot spec</Typography>
        <Typography variant="caption" sx={{ fontFamily: 'monospace', color: 'text.secondary' }}>robot-spec.json</Typography>
      </Stack>
      <Box sx={{ display: 'grid', gridTemplateColumns: '110px 1fr', rowGap: 1, columnGap: 1.5 }}>
        {spec.map(f => (
          <Box key={f.key} sx={{ display: 'contents' }}>
            <Typography variant="body2" color="text.secondary">{f.label}</Typography>
            <Typography variant="body2" sx={{ fontWeight: 600 }}>{f.value}</Typography>
          </Box>
        ))}
      </Box>
    </Paper>
  )
}

function VideoCard() {
  const { video, setVideo } = useProject()
  const input = useRef<HTMLInputElement>(null)
  const pick = (f?: File) => { if (f) setVideo({ name: f.name, url: URL.createObjectURL(f) }) }
  return (
    <Paper sx={{ p: 2 }}>
      <Typography variant="subtitle2" sx={{ mb: 1 }}>Demonstration video</Typography>
      <input ref={input} type="file" accept="video/*" hidden onChange={e => pick(e.target.files?.[0])} />
      {video ? (
        <Stack spacing={1}>
          <Box component="video" src={video.url} controls sx={{ width: '100%', borderRadius: 2, bgcolor: '#000', maxHeight: 180 }} />
          <Typography variant="caption" color="text.secondary">{video.name} · stays in your browser in this demo</Typography>
        </Stack>
      ) : (
        <Box onClick={() => input.current?.click()}
          onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); pick(e.dataTransfer.files?.[0]) }}
          sx={{ cursor: 'pointer', border: `1.5px dashed ${brand.line}`, borderRadius: 3, p: 3, textAlign: 'center', '&:hover': { borderColor: brand.orange, bgcolor: alpha(brand.orange, 0.04) } }}>
          <CloudUpload sx={{ color: brand.orange, mb: 1 }} />
          <Typography variant="body2" sx={{ fontWeight: 600 }}>Drop a phone video here, or click to choose</Typography>
          <Typography variant="caption" color="text.secondary">Under 30 s, one task, hands visible</Typography>
        </Box>
      )}
      <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mt: 1.5, color: 'text.secondary' }}>
        <Videocam sx={{ fontSize: 18, color: brand.amber }} />
        <Typography variant="caption">Demo motion: 4 waypoints extracted (see the Design view's waypoint layer)</Typography>
      </Stack>
      {video && <Button size="small" sx={{ mt: 1 }} onClick={() => setVideo(null)}>Replace video</Button>}
    </Paper>
  )
}

export default function DescribePage() {
  return (
    <Stack spacing={2.5}>
      <Box>
        <Typography variant="h4">Describe</Typography>
        <Typography color="text.secondary">Tell Daedalus what the robot should do and show it once. No engineering terms needed.</Typography>
      </Box>
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', lg: '1.3fr 1fr' }, gap: 2 }}>
        <Chat />
        <Stack spacing={2}>
          <SpecCard />
          <VideoCard />
        </Stack>
      </Box>
      <CheckpointBar group="understand" detail="Check the spec and the video, then confirm to start the design." />
    </Stack>
  )
}

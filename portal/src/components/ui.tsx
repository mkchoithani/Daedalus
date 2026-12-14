import type { ReactNode } from 'react'
import { Box, Stack, Typography, type TypographyProps } from '@mui/material'
import { alpha } from '@mui/material/styles'
import { brand, displayGradient, DISPLAY_FONT } from '../theme'

/** Text filled with the teal display gradient. */
export function GradientText({ children, sx, ...p }: TypographyProps) {
  return (
    <Typography {...p} sx={{ backgroundImage: displayGradient, backgroundClip: 'text', WebkitBackgroundClip: 'text', color: 'transparent', WebkitTextFillColor: 'transparent', ...sx }}>
      {children}
    </Typography>
  )
}

/** Small uppercase teal label above a heading. */
export function Eyebrow({ children }: { children: ReactNode }) {
  return <Typography variant="overline" sx={{ color: brand.accent, fontSize: 12, display: 'block' }}>{children}</Typography>
}

export function PageHeader({ eyebrow, title, subtitle, right }: { eyebrow: string; title: string; subtitle: string; right?: ReactNode }) {
  return (
    <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'flex-end' }, justifyContent: 'space-between' }}>
      <Box>
        <Eyebrow>{eyebrow}</Eyebrow>
        <GradientText variant="h3" sx={{ fontSize: { xs: 36, md: 52 }, lineHeight: 1.05, pb: 0.5 }}>{title}</GradientText>
        <Typography color="text.secondary" sx={{ mt: 1, maxWidth: 640 }}>{subtitle}</Typography>
      </Box>
      {right}
    </Stack>
  )
}

/** A big gradient figure with a small unit and a caption, under a thin rule. */
export function StatBlock({ value, unit, label, tone }: { value: string; unit?: string; label: string; tone?: string }) {
  return (
    <Box sx={{ pt: 1.5, borderTop: `1px solid ${alpha(brand.accent, 0.35)}`, minWidth: 0 }}>
      <Stack direction="row" spacing={0.75} sx={{ alignItems: 'baseline' }}>
        {tone ? (
          <Typography sx={{ fontFamily: DISPLAY_FONT, fontWeight: 600, fontSize: 40, lineHeight: 1, color: tone }}>{value}</Typography>
        ) : (
          <GradientText sx={{ fontFamily: DISPLAY_FONT, fontWeight: 600, fontSize: 40, lineHeight: 1 }}>{value}</GradientText>
        )}
        {unit && <Typography sx={{ fontFamily: DISPLAY_FONT, fontWeight: 600, fontSize: 18, color: tone ?? brand.accent }}>{unit}</Typography>}
      </Stack>
      <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.75 }}>{label}</Typography>
    </Box>
  )
}

/** A soft glowing status pill, e.g. "Demo data". */
export function GlowBadge({ children, color = brand.accent }: { children: ReactNode; color?: string }) {
  return (
    <Stack direction="row" spacing={0.75} sx={{ alignItems: 'center', px: 1.25, py: 0.4, borderRadius: 999, bgcolor: alpha(color, 0.14), border: `1px solid ${alpha(color, 0.4)}`, boxShadow: `0 0 18px ${alpha(color, 0.25)}`, width: 'fit-content' }}>
      <Box sx={{ width: 6, height: 6, borderRadius: '50%', bgcolor: color, boxShadow: `0 0 8px ${color}` }} />
      <Typography sx={{ fontFamily: DISPLAY_FONT, fontSize: 11, fontWeight: 600, letterSpacing: '0.12em', textTransform: 'uppercase', color }}>{children}</Typography>
    </Stack>
  )
}

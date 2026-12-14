import { createTheme, alpha } from '@mui/material/styles'
import '@fontsource-variable/outfit'
import '@fontsource-variable/inter'

// Daedalus "deep teal" palette: black canvas, one cool accent family used sparingly.
export const brand = {
  accentDeep: '#0A8AA6',
  accent: '#3FB4C6', // active state, primary actions
  accentPale: '#CDF3EE',
  done: '#8FDCCF', // completed stages, passing checks
  amber: '#F5B454', // warnings, video waypoints
  red: '#F06464',
  bg: '#030405',
  bgDeep: '#000000',
  card: '#0A0F12',
  cardRaised: '#10171B',
  line: '#1A2328',
  guide: 'rgba(255,255,255,0.045)',
  muted: '#8E9AA3',
  text: '#F3F6F7',
}

/** The signature display gradient: deep teal → teal → pale mint, top to bottom. */
export const displayGradient = `linear-gradient(180deg, ${brand.accentDeep} 15%, ${brand.accent} 55%, ${brand.accentPale} 100%)`
export const buttonGradient = `linear-gradient(90deg, #06343F 0%, ${brand.accentDeep} 55%, ${brand.accent} 100%)`
export const cardTint = `linear-gradient(180deg, ${alpha(brand.accent, 0.06)} 0%, ${alpha(brand.accent, 0)} 60%)`

export const DISPLAY_FONT = '"Outfit Variable", "Outfit", "Inter Variable", sans-serif'
const BODY_FONT = '"Inter Variable", "Inter", "Helvetica Neue", Arial, sans-serif'

export const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: { main: brand.accent, contrastText: '#02181D' },
    secondary: { main: brand.done, contrastText: '#02181D' },
    warning: { main: brand.amber },
    error: { main: brand.red },
    success: { main: brand.done },
    background: { default: brand.bg, paper: brand.card },
    divider: brand.line,
    text: { primary: brand.text, secondary: brand.muted },
  },
  shape: { borderRadius: 14 },
  typography: {
    fontFamily: BODY_FONT,
    h1: { fontFamily: DISPLAY_FONT, fontWeight: 700, letterSpacing: '-0.02em' },
    h2: { fontFamily: DISPLAY_FONT, fontWeight: 700, letterSpacing: '-0.02em' },
    h3: { fontFamily: DISPLAY_FONT, fontWeight: 700, letterSpacing: '-0.015em' },
    h4: { fontFamily: DISPLAY_FONT, fontWeight: 700, letterSpacing: '-0.01em' },
    h5: { fontFamily: DISPLAY_FONT, fontWeight: 600 },
    h6: { fontFamily: DISPLAY_FONT, fontWeight: 600 },
    subtitle1: { fontFamily: DISPLAY_FONT, fontWeight: 600 },
    subtitle2: { fontFamily: DISPLAY_FONT, fontWeight: 600, fontSize: '0.95rem' },
    overline: { fontFamily: DISPLAY_FONT, fontWeight: 600, letterSpacing: '0.16em', lineHeight: 1.6 },
    button: { fontFamily: DISPLAY_FONT, textTransform: 'none', fontWeight: 500, letterSpacing: '0.01em' },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: {
          backgroundColor: brand.bg,
          // Faint vertical guide lines marking a 4-column grid, fixed behind everything.
          backgroundImage: `linear-gradient(90deg, ${brand.guide} 1px, transparent 1px)`,
          backgroundSize: '25% 100%',
          backgroundAttachment: 'fixed',
        },
      },
    },
    MuiPaper: {
      defaultProps: { elevation: 0 },
      styleOverrides: {
        root: { backgroundColor: brand.card, backgroundImage: cardTint, border: `1px solid ${brand.line}` },
      },
    },
    MuiDrawer: {
      styleOverrides: { paper: { backgroundColor: alpha('#000', 0.6), backgroundImage: 'none', backdropFilter: 'blur(14px)', borderWidth: '0 1px 0 0' } },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: {
          borderRadius: 10,
          paddingInline: 18,
          variants: [
            {
              props: { variant: 'contained', color: 'primary' },
              style: {
                backgroundImage: buttonGradient,
                color: brand.text,
                border: `1px solid ${alpha(brand.accent, 0.5)}`,
                '&:hover': { backgroundImage: buttonGradient, filter: 'brightness(1.15)' },
                '&.Mui-disabled': { backgroundImage: 'none', border: `1px solid ${brand.line}` },
              },
            },
            { props: { variant: 'outlined' }, style: { borderColor: brand.line } },
          ],
        },
      },
    },
    MuiChip: { styleOverrides: { root: { fontWeight: 600, fontFamily: DISPLAY_FONT } } },
    MuiTableCell: {
      styleOverrides: {
        root: { borderColor: brand.line },
        head: { color: brand.muted, fontWeight: 600, fontFamily: DISPLAY_FONT, fontSize: 12, letterSpacing: '0.06em', textTransform: 'uppercase' },
      },
    },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          borderRadius: 10,
          '&.Mui-selected': { backgroundColor: alpha(brand.accent, 0.1), boxShadow: `inset 0 0 0 1px ${alpha(brand.accent, 0.35)}` },
          '&.Mui-selected:hover': { backgroundColor: alpha(brand.accent, 0.16) },
        },
      },
    },
    MuiLinearProgress: { styleOverrides: { bar: { backgroundImage: buttonGradient } } },
    MuiSlider: { styleOverrides: { thumb: { width: 12, height: 12 }, rail: { opacity: 0.25 } } },
    MuiTooltip: { styleOverrides: { tooltip: { backgroundColor: brand.cardRaised, border: `1px solid ${brand.line}`, fontSize: 12 } } },
  },
})

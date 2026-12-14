import { createTheme, alpha } from '@mui/material/styles'

// Daedalus "forge graphite" palette, shared with the README art and the pitch deck.
export const brand = {
  orange: '#FF6B1A',
  mint: '#2EC4B6',
  amber: '#FFB347',
  red: '#FF5C5C',
  bg: '#14161A',
  bgDeep: '#111317',
  card: '#1E232B',
  cardRaised: '#252B34',
  line: '#2E343D',
  muted: '#A9B1BC',
  text: '#F2F4F7',
}

export const theme = createTheme({
  palette: {
    mode: 'dark',
    primary: { main: brand.orange, contrastText: '#14161A' },
    secondary: { main: brand.mint, contrastText: '#14161A' },
    warning: { main: brand.amber },
    error: { main: brand.red },
    success: { main: brand.mint },
    background: { default: brand.bg, paper: brand.card },
    divider: brand.line,
    text: { primary: brand.text, secondary: brand.muted },
  },
  shape: { borderRadius: 12 },
  typography: {
    fontFamily: '"Inter", "Roboto", "Helvetica Neue", Arial, sans-serif',
    h4: { fontWeight: 700, letterSpacing: '-0.01em' },
    h5: { fontWeight: 700 },
    h6: { fontWeight: 700 },
    subtitle2: { fontWeight: 700 },
    overline: { fontWeight: 700, letterSpacing: '0.14em', lineHeight: 1.6 },
    button: { textTransform: 'none', fontWeight: 600 },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        body: {
          backgroundColor: brand.bg,
          backgroundImage: `linear-gradient(${alpha('#fff', 0.025)} 1px, transparent 1px), linear-gradient(90deg, ${alpha('#fff', 0.025)} 1px, transparent 1px)`,
          backgroundSize: '40px 40px',
        },
      },
    },
    MuiPaper: {
      defaultProps: { elevation: 0 },
      styleOverrides: { root: { backgroundImage: 'none', border: `1px solid ${brand.line}` } },
    },
    MuiAppBar: {
      styleOverrides: {
        root: { backgroundColor: alpha(brand.bgDeep, 0.85), backdropFilter: 'blur(10px)', borderWidth: '0 0 1px 0' },
      },
    },
    MuiDrawer: { styleOverrides: { paper: { backgroundColor: brand.bgDeep, borderWidth: '0 1px 0 0' } } },
    MuiButton: { defaultProps: { disableElevation: true }, styleOverrides: { root: { borderRadius: 10 } } },
    MuiChip: { styleOverrides: { root: { fontWeight: 600 } } },
    MuiTableCell: { styleOverrides: { root: { borderColor: brand.line }, head: { color: brand.muted, fontWeight: 700 } } },
    MuiListItemButton: {
      styleOverrides: {
        root: {
          borderRadius: 10,
          '&.Mui-selected': { backgroundColor: alpha(brand.orange, 0.14) },
          '&.Mui-selected:hover': { backgroundColor: alpha(brand.orange, 0.2) },
        },
      },
    },
    MuiTooltip: { styleOverrides: { tooltip: { backgroundColor: brand.cardRaised, border: `1px solid ${brand.line}`, fontSize: 12 } } },
  },
})

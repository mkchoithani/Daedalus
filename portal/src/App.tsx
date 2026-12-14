import { lazy, Suspense, type ReactNode } from 'react'
import { AnimatePresence, MotionConfig, motion } from 'motion/react'
import { Bot } from 'lucide-react'
import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { cn } from '@/lib/utils'
import { GROUPS, STAGES } from '@/data/project'
import { useProject } from '@/data/ProjectContext'
import { GlowPill, GROUP_ICONS } from '@/components/kit'

// Each page is its own chunk; the Design page's 3D stage is split further (see DesignPage).
const DescribePage = lazy(() => import('@/pages/DescribePage'))
const DesignPage = lazy(() => import('@/pages/DesignPage'))
const BuildPage = lazy(() => import('@/pages/BuildPage'))
const TrainPage = lazy(() => import('@/pages/TrainPage'))
const page = (el: ReactNode) => <Suspense fallback={null}>{el}</Suspense>

const dotClass = { done: 'bg-done', active: 'bg-teal shadow-[0_0_8px_var(--color-teal)]', pending: 'bg-white/15' } as const

function StepNav() {
  const { groupStatus, stageStatus } = useProject()
  const { pathname } = useLocation()
  return (
    <nav className="flex items-center gap-1 rounded-xl bg-white/[0.03] p-1">
      {GROUPS.map((g, i) => {
        const Icon = GROUP_ICONS[g.id]
        const active = pathname.startsWith(g.path)
        const st = groupStatus(g.id)
        return (
          <NavLink key={g.id} to={g.path} className="relative rounded-lg px-3.5 py-2 outline-none">
            {active && (
              <motion.span layoutId="step-pill" className="absolute inset-0 rounded-lg border border-teal/40 bg-teal/[0.12]" transition={{ type: 'spring', stiffness: 420, damping: 34 }} />
            )}
            <span className="relative flex items-center gap-2.5">
              <Icon className={cn('size-4', st === 'done' ? 'text-done' : st === 'active' ? 'text-teal' : 'text-muted-foreground')} />
              <span className={cn('font-display text-sm', active ? 'text-foreground' : 'text-muted-foreground')}>
                <span className="mr-1.5 font-mono text-[11px] opacity-60">0{i + 1}</span>{g.name}
              </span>
              <span className="ml-0.5 flex gap-1">
                {STAGES.filter(s => s.group === g.id).map(s => (
                  <Tooltip key={s.id}>
                    <TooltipTrigger asChild><span className={cn('size-1.5 rounded-full', dotClass[stageStatus(s.id)])} /></TooltipTrigger>
                    <TooltipContent>{s.name}</TooltipContent>
                  </Tooltip>
                ))}
              </span>
            </span>
          </NavLink>
        )
      })}
    </nav>
  )
}

function TopBar() {
  const { progress } = useProject()
  return (
    <header className="sticky top-3 z-30 mx-auto w-full max-w-[1440px] px-4 md:px-6">
      <div className="glass flex items-center gap-4 rounded-2xl px-4 py-2.5">
        <div className="flex items-center gap-2.5 pr-2">
          <span className="grid size-9 place-items-center rounded-xl border border-teal/50 bg-teal/10 shadow-[0_0_22px_rgb(63_180_198/0.3)]">
            <Bot className="size-[18px] text-teal" />
          </span>
          <div className="leading-tight">
            <p className="font-display text-[17px] font-semibold tracking-tight">Daedalus</p>
            <p className="text-[11px] text-muted-foreground">Bench sorting arm</p>
          </div>
        </div>
        <div className="mx-auto hidden lg:block"><StepNav /></div>
        <div className="ml-auto flex items-center gap-4 lg:ml-0">
          <GlowPill tone="warn">Demo data</GlowPill>
          <div className="hidden w-36 md:block">
            <div className="mb-1 flex justify-between text-[11px] text-muted-foreground">
              <span>Pipeline</span><span className="font-mono">{Math.round(progress * 100)}%</span>
            </div>
            <div className="h-1 overflow-hidden rounded-full bg-white/10">
              <motion.div className="h-full rounded-full bg-gradient-to-r from-teal-deep to-teal-pale" animate={{ width: `${progress * 100}%` }} transition={{ type: 'spring', stiffness: 120, damping: 20 }} />
            </div>
          </div>
        </div>
      </div>
      <div className="mt-2 flex justify-center lg:hidden"><div className="glass rounded-2xl p-1"><StepNav /></div></div>
    </header>
  )
}

export default function App() {
  const location = useLocation()
  return (
    <MotionConfig reducedMotion="user">
    <div className="min-h-screen pb-16">
      <TopBar />
      <main className="mx-auto w-full max-w-[1440px] px-4 pt-10 md:px-6">
        <AnimatePresence mode="wait">
          <Routes location={location} key={location.pathname}>
            <Route path="/" element={<Navigate to="/design" replace />} />
            <Route path="/describe" element={page(<DescribePage />)} />
            <Route path="/design" element={page(<DesignPage />)} />
            <Route path="/build" element={page(<BuildPage />)} />
            <Route path="/train" element={page(<TrainPage />)} />
            <Route path="*" element={<Navigate to="/design" replace />} />
          </Routes>
        </AnimatePresence>
      </main>
      <footer className="mx-auto mt-16 max-w-[1440px] px-6 text-xs text-muted-foreground">
        Demo build on sample data · the 3D arm is the project's CAD model (cad/arm.py)
      </footer>
    </div>
    </MotionConfig>
  )
}

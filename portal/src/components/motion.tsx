import { useEffect, useRef, type ReactNode } from 'react'
import { animate, motion, useInView, useMotionValue, useTransform, type Variants } from 'motion/react'

const EASE = [0.22, 1, 0.36, 1] as const

/** Children fade and rise in one after another. Wrap items in <StaggerItem>. */
export function Stagger({ children, className, delay = 0, step = 0.06 }: { children: ReactNode; className?: string; delay?: number; step?: number }) {
  const variants: Variants = { hidden: {}, show: { transition: { staggerChildren: step, delayChildren: delay } } }
  return (
    <motion.div className={className} variants={variants} initial="hidden" animate="show">
      {children}
    </motion.div>
  )
}

export function StaggerItem({ children, className }: { children: ReactNode; className?: string }) {
  const variants: Variants = {
    hidden: { opacity: 0, y: 14, filter: 'blur(6px)' },
    show: { opacity: 1, y: 0, filter: 'blur(0px)', transition: { duration: 0.6, ease: EASE } },
  }
  return <motion.div className={className} variants={variants}>{children}</motion.div>
}

/** A number that counts up from 0 when it scrolls into view. */
export function CountUp({ value, decimals = 0, prefix = '', duration = 1.4 }: { value: number; decimals?: number; prefix?: string; duration?: number }) {
  const ref = useRef<HTMLSpanElement>(null)
  const inView = useInView(ref, { once: true })
  const mv = useMotionValue(0)
  const text = useTransform(mv, v => prefix + v.toFixed(decimals))
  useEffect(() => {
    if (!inView) return
    const c = animate(mv, value, { duration, ease: EASE })
    return () => c.stop()
  }, [inView, value, duration, mv])
  return <motion.span ref={ref}>{text}</motion.span>
}

/** Page wrapper used by the router transition. */
export function Page({ children }: { children: ReactNode }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0, transition: { duration: 0.5, ease: EASE } }}
      exit={{ opacity: 0, y: -6, transition: { duration: 0.2 } }}
      className="flex flex-col gap-8"
    >
      {children}
    </motion.div>
  )
}

import { motion, animate, useMotionValue, useTransform } from "framer-motion";
import { useEffect, useState, type ReactNode } from "react";
import { cn } from "@/lib/utils";

export function Page({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45, ease: "easeOut" }} className={className}>
      {children}
    </motion.div>
  );
}

export function Panel({ children, className, delay = 0, glow, lift = true }: { children: ReactNode; className?: string; delay?: number; glow?: boolean; lift?: boolean }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, delay }}
      whileHover={lift ? { y: -4 } : {}}
      className={cn("min-w-0 rounded-2xl border bg-panel p-6 shadow-card transition-shadow", glow ? "border-teal-bright/50 shadow-glow" : "hover:border-teal-bright/40", className)}
    >
      {children}
    </motion.div>
  );
}

export function scoreTone(score: number) {
  return score >= 75 ? "text-success" : score >= 50 ? "text-warning" : "text-destructive";
}
export function scoreLabel(score: number) {
  return score >= 75 ? "Strong compatibility" : score >= 50 ? "Improvement needed" : "Poor compatibility";
}

export function AtsRing({ score, size = 180, caption }: { score: number; size?: number; caption?: string }) {
  const r = size / 2 - 12;
  const c = 2 * Math.PI * r;
  const mv = useMotionValue(0);
  const offset = useTransform(mv, (v) => c - (v / 100) * c);
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const ctl = animate(mv, score, { duration: 1.6, ease: "easeOut", onUpdate: (v) => setShown(Math.round(v)) });
    return () => ctl.stop();
  }, [score, mv]);
  return (
    <div className="relative grid place-items-center" style={{ width: size, height: size }}>
      <div className="absolute inset-3 rounded-full bg-navy/60" />
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} strokeWidth={10} className="fill-none stroke-navy" />
        <motion.circle cx={size / 2} cy={size / 2} r={r} strokeWidth={10} strokeLinecap="round" className="fill-none stroke-teal-bright" strokeDasharray={c} style={{ strokeDashoffset: offset }} />
      </svg>
      <div className="absolute text-center">
        <div className="font-display text-5xl font-bold text-teal-bright">{shown}</div>
        <div className={cn("text-xs font-semibold", scoreTone(score))}>{caption ?? scoreLabel(score)}</div>
      </div>
    </div>
  );
}

export function Bar({ value, label, delay = 0, tone = "bg-teal-gradient" }: { value: number; label?: string; delay?: number; tone?: string }) {
  return (
    <div className="space-y-1.5">
      {label && (
        <div className="flex justify-between text-sm"><span>{label}</span><span className="text-muted-foreground">{value}%</span></div>
      )}
      <div className="h-2 overflow-hidden rounded-full bg-navy">
        <motion.div initial={{ width: 0 }} animate={{ width: `${value}%` }} transition={{ duration: 1.1, delay, ease: "easeOut" }} className={cn("h-full rounded-full", tone)} />
      </div>
    </div>
  );
}

export function Loader({ label = "Analyzing…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 text-muted-foreground">
      <div className="flex gap-1">
        {[0, 1, 2].map((i) => (
          <motion.span key={i} className="h-2 w-2 rounded-full bg-teal-bright" animate={{ opacity: [0.3, 1, 0.3], y: [0, -4, 0] }} transition={{ repeat: Infinity, duration: 0.9, delay: i * 0.15 }} />
        ))}
      </div>
      {label}
    </div>
  );
}

export function PageHeader({ title, sub, action }: { title: string; sub?: string; action?: ReactNode }) {
  return (
    <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl font-bold">{title}</h1>
        {sub && <p className="mt-1 text-muted-foreground">{sub}</p>}
      </div>
      {action}
    </div>
  );
}

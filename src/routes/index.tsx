import { createFileRoute, Link } from "@tanstack/react-router";
import { motion } from "framer-motion";
import { Sparkles, Gauge, Radar, FilePen, ArrowRight, CheckCircle2, Brain } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Logo } from "@/components/skillcv/Logo";
import { seo } from "@/lib/seo";

export const Route = createFileRoute("/")({
  head: () => seo("AI Resume Builder & ATS Checker", "Build ATS-ready resumes, check your score, and close skill gaps with SkillCV's AI."),
  component: Landing,
});

const features = [
  { icon: FilePen, title: "AI Resume Builder", text: "Build resumes in five templates, with optional AI help to sharpen your wording." },
  { icon: Gauge, title: "ATS Score Checker", text: "Compare your resume with a real job description using transparent, explainable scoring." },
  { icon: Radar, title: "Skill Gap Analyzer", text: "Compare your skills to a target role and get a roadmap of what to learn next." },
];

function Landing() {
  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-20 border-b border-border/50 bg-background/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <Logo />
          <nav className="hidden gap-8 text-sm text-muted-foreground md:flex">
            <a href="#features" className="hover:text-teal-light">Features</a>
            <a href="#how" className="hover:text-teal-light">How it works</a>
            <Link to="/templates" className="hover:text-teal-light">Templates</Link>
          </nav>
          <div className="flex gap-2">
            <Button asChild variant="ghost"><Link to="/login">Sign in</Link></Button>
            <Button asChild variant="teal"><Link to="/register">Get started</Link></Button>
          </div>
        </div>
      </header>

      <section className="relative overflow-hidden bg-hero">
        <div className="absolute inset-0 grid-bg opacity-30 [mask-image:radial-gradient(ellipse_at_center,black,transparent_70%)]" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-16 px-6 py-24 lg:grid-cols-2 lg:py-32">
          <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7 }}>
            <span className="inline-flex items-center gap-2 rounded-full border border-teal-bright/30 bg-navy/60 px-3 py-1 text-xs font-medium text-teal-light"><Sparkles className="h-3.5 w-3.5" /> AI-powered career toolkit</span>
            <h1 className="mt-6 text-5xl font-bold leading-[1.05] md:text-6xl">Resumes that get past the bots and <span className="text-teal-gradient">into interviews.</span></h1>
            <p className="mt-6 max-w-lg text-lg text-muted-foreground">Build, score and improve your resume with AI. Know exactly what recruiters' systems see — and what skills to add next.</p>
            <div className="mt-10 flex flex-wrap gap-3">
              <motion.div whileHover={{ scale: 1.03 }} whileTap={{ scale: 0.98 }}>
                <Button asChild size="lg" variant="teal"><Link to="/register">Build my resume <ArrowRight className="h-4 w-4" /></Link></Button>
              </motion.div>
              <motion.div whileHover={{ scale: 1.03 }}>
                <Button asChild size="lg" variant="outline"><Link to="/ats">Check ATS score</Link></Button>
              </motion.div>
            </div>
            <div className="mt-8 flex gap-6 text-sm text-muted-foreground">
              {["Free to start", "ATS-friendly exports", "No design skills needed"].map((t) => (
                <span key={t} className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-teal-bright" />{t}</span>
              ))}
            </div>
          </motion.div>

          <div className="relative h-[460px]" aria-hidden="true">
            <motion.div initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.8, delay: 0.2 }} className="absolute inset-0 m-auto h-fit w-72 rounded-2xl border bg-panel p-6 shadow-card">
              <div className="mb-4 flex items-center gap-2 text-sm text-muted-foreground"><Brain className="h-4 w-4 text-teal-bright" /> Your score appears here</div>
              <div className="grid h-40 place-items-center rounded-xl border border-dashed text-center text-xs text-muted-foreground">Check a resume against a real job description to see your ATS score</div>
            </motion.div>
            <motion.div animate={{ y: [0, -12, 0] }} transition={{ repeat: Infinity, duration: 5, ease: "easeInOut" }} className="absolute left-0 top-6 w-56 rounded-xl border bg-card/90 p-4 shadow-card backdrop-blur">
              <div className="text-xs text-muted-foreground">Step 1</div>
              <div className="mt-1 font-display font-semibold">Build or upload your resume</div>
            </motion.div>
            <motion.div animate={{ y: [0, 14, 0] }} transition={{ repeat: Infinity, duration: 6, ease: "easeInOut" }} className="absolute bottom-6 right-0 w-60 rounded-xl border border-teal-bright/40 bg-card/90 p-4 shadow-glow backdrop-blur">
              <div className="text-xs text-muted-foreground">Step 3</div>
              <div className="mt-1 font-display font-semibold">Close the gaps for your target role</div>
            </motion.div>
          </div>
        </div>
      </section>

      <section id="features" className="mx-auto max-w-7xl px-6 py-24">
        <h2 className="text-center text-4xl font-bold">Everything you need to <span className="text-teal-gradient">get hired</span></h2>
        <div className="mt-14 grid gap-6 md:grid-cols-3">
          {features.map((f, i) => (
            <motion.div key={f.title} initial={{ opacity: 0, y: 30 }} whileInView={{ opacity: 1, y: 0 }} viewport={{ once: true }} transition={{ delay: i * 0.12 }} whileHover={{ y: -8 }} className="rounded-2xl border bg-panel p-8 shadow-card transition-shadow hover:border-teal-bright/40 hover:shadow-glow">
              <div className="grid h-12 w-12 place-items-center rounded-xl bg-navy text-teal-bright"><f.icon className="h-6 w-6" /></div>
              <h3 className="mt-6 text-xl font-semibold">{f.title}</h3>
              <p className="mt-2 text-muted-foreground">{f.text}</p>
            </motion.div>
          ))}
        </div>
      </section>

      <section id="how" className="border-y bg-surface">
        <div className="mx-auto grid max-w-7xl gap-10 px-6 py-24 md:grid-cols-3">
          {["Upload or start fresh", "Get your ATS score", "Fix gaps & export"].map((s, i) => (
            <motion.div key={s} initial={{ opacity: 0 }} whileInView={{ opacity: 1 }} viewport={{ once: true }} transition={{ delay: i * 0.15 }}>
              <div className="font-display text-5xl font-bold text-teal-bright/80">0{i + 1}</div>
              <h3 className="mt-3 text-xl font-semibold">{s}</h3>
            </motion.div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-4xl px-6 py-24 text-center">
        <h2 className="text-4xl font-bold">Ready to land your next role?</h2>
        <motion.div className="mt-8 inline-block" whileHover={{ scale: 1.05 }}>
          <Button asChild size="lg" variant="teal"><Link to="/register">Create free account</Link></Button>
        </motion.div>
      </section>
      <footer className="border-t py-8 text-center text-sm text-muted-foreground">© 2026 SkillCV</footer>
    </div>
  );
}

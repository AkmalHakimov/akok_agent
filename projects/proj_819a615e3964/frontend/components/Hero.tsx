export default function Hero() {
  return (
    <header className="relative overflow-hidden border-b border-slate-800 bg-slate-950/80">
      <div className="absolute inset-0 -z-10 bg-[radial-gradient(circle_at_20%_20%,rgba(34,211,238,0.2),transparent_45%)]" />
      <div className="mx-auto max-w-6xl px-6 py-24 sm:px-10 lg:px-12">
        <p className="inline-flex rounded-full border border-cyan-400/40 bg-cyan-400/10 px-4 py-1 text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300">
          SaaS Growth Platform
        </p>
        <h1 className="mt-8 max-w-3xl text-4xl font-bold leading-tight sm:text-5xl lg:text-6xl">
          Launch faster with a modern operating system for your startup
        </h1>
        <p className="mt-6 max-w-2xl text-lg leading-8 text-slate-300">
          Unify onboarding, analytics, and customer engagement so your team can focus on building products users love.
        </p>
        <div className="mt-10 flex flex-wrap gap-4">
          <a
            href="#pricing"
            className="rounded-xl bg-cyan-400 px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300"
          >
            View pricing
          </a>
          <a
            href="#contact"
            className="rounded-xl border border-slate-700 px-6 py-3 text-sm font-semibold text-slate-100 transition hover:border-slate-500"
          >
            Contact sales
          </a>
        </div>
      </div>
    </header>
  );
}

import ContactForm from "../components/ContactForm";
import Hero from "../components/Hero";
import Pricing from "../components/Pricing";

const features = [
  {
    title: "Automated Workflows",
    description: "Build, deploy, and monitor product flows from one dashboard.",
  },
  {
    title: "Live Analytics",
    description: "Track conversion, activation, and retention metrics in real time.",
  },
  {
    title: "Team Collaboration",
    description: "Coordinate launches with role-based access and shared project spaces.",
  },
];

export default function Page() {
  return (
    <main className="min-h-screen bg-slate-950 text-slate-100">
      <Hero />
      <section id="features" className="mx-auto max-w-6xl px-6 py-20 sm:px-10 lg:px-12">
        <div className="mb-10 max-w-2xl">
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300">Features</p>
          <h2 className="mt-3 text-3xl font-semibold sm:text-4xl">Everything your SaaS team needs to ship faster</h2>
          <p className="mt-4 text-slate-300">Operate confidently with predictable growth tooling, clear metrics, and built-in collaboration.</p>
        </div>
        <div className="grid gap-6 md:grid-cols-3">
          {features.map((feature) => (
            <article
              key={feature.title}
              className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-lg shadow-cyan-900/10"
            >
              <h3 className="text-xl font-semibold">{feature.title}</h3>
              <p className="mt-3 text-sm leading-7 text-slate-300">{feature.description}</p>
            </article>
          ))}
        </div>
      </section>
      <Pricing />
      <ContactForm />
      <section className="border-t border-slate-800 bg-slate-900/40">
        <div className="mx-auto flex max-w-6xl flex-col items-start gap-6 px-6 py-16 sm:px-10 lg:flex-row lg:items-center lg:justify-between lg:px-12">
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300">Ready to launch</p>
            <h2 className="mt-3 text-3xl font-semibold">Turn your roadmap into revenue</h2>
          </div>
          <a
            href="#contact"
            className="rounded-xl bg-cyan-400 px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300"
          >
            Book a live demo
          </a>
        </div>
      </section>
    </main>
  );
}

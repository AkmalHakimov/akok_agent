const tiers = [
  {
    name: "Starter",
    price: "$29",
    description: "For solo founders validating product-market fit.",
    features: ["Up to 3 team members", "Basic analytics", "Email support"],
  },
  {
    name: "Growth",
    price: "$99",
    description: "For growing teams scaling acquisition and retention.",
    features: ["Up to 20 team members", "Advanced analytics", "Automated workflows"],
    highlighted: true,
  },
  {
    name: "Enterprise",
    price: "$249",
    description: "For mature SaaS organizations requiring control and security.",
    features: ["Unlimited seats", "Custom integrations", "Priority support"],
  },
];

export default function Pricing() {
  return (
    <section id="pricing" className="border-y border-slate-800 bg-slate-900/50">
      <div className="mx-auto max-w-6xl px-6 py-20 sm:px-10 lg:px-12">
        <div className="mb-10 max-w-2xl">
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300">Pricing</p>
          <h2 className="mt-3 text-3xl font-semibold sm:text-4xl">Flexible plans for every growth stage</h2>
          <p className="mt-4 text-slate-300">Choose a plan that matches your current momentum and upgrade anytime.</p>
        </div>
        <div className="grid gap-6 md:grid-cols-3">
          {tiers.map((tier) => (
            <article
              key={tier.name}
              className={`rounded-2xl border p-6 ${
                tier.highlighted
                  ? "border-cyan-300 bg-cyan-300/10 shadow-xl shadow-cyan-900/20"
                  : "border-slate-800 bg-slate-950/70"
              }`}
            >
              <h3 className="text-xl font-semibold">{tier.name}</h3>
              <p className="mt-2 text-4xl font-bold">{tier.price}<span className="text-base font-medium text-slate-400">/mo</span></p>
              <p className="mt-4 text-sm leading-7 text-slate-300">{tier.description}</p>
              <ul className="mt-6 space-y-3 text-sm text-slate-200">
                {tier.features.map((feature) => (
                  <li key={feature} className="flex items-start gap-2">
                    <span className="mt-1 inline-block h-2 w-2 rounded-full bg-cyan-300" />
                    <span>{feature}</span>
                  </li>
                ))}
              </ul>
              <button
                type="button"
                className="mt-8 w-full rounded-xl bg-slate-100 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-white"
              >
                Choose {tier.name}
              </button>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

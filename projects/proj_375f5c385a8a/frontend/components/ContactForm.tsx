export default function ContactForm() {
  return (
    <section id="contact" className="mx-auto max-w-6xl px-6 py-20 sm:px-10 lg:px-12">
      <div className="grid gap-10 rounded-2xl border border-slate-800 bg-slate-900/40 p-8 lg:grid-cols-2 lg:p-10">
        <div>
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300">Contact</p>
          <h2 className="mt-3 text-3xl font-semibold">Talk to our team</h2>
          <p className="mt-4 text-slate-300">
            Share your goals and we will prepare a tailored rollout plan for your product and team.
          </p>
        </div>
        <form className="space-y-5" action="#" method="post">
          <div>
            <label htmlFor="name" className="mb-2 block text-sm font-medium text-slate-200">
              Name
            </label>
            <input
              id="name"
              name="name"
              type="text"
              required
              className="w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-slate-100 outline-none transition focus:border-cyan-300"
              placeholder="Jane Founder"
            />
          </div>
          <div>
            <label htmlFor="email" className="mb-2 block text-sm font-medium text-slate-200">
              Work Email
            </label>
            <input
              id="email"
              name="email"
              type="email"
              required
              className="w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-slate-100 outline-none transition focus:border-cyan-300"
              placeholder="jane@company.com"
            />
          </div>
          <div>
            <label htmlFor="message" className="mb-2 block text-sm font-medium text-slate-200">
              Message
            </label>
            <textarea
              id="message"
              name="message"
              rows={5}
              required
              className="w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-slate-100 outline-none transition focus:border-cyan-300"
              placeholder="Tell us about your product and goals."
            />
          </div>
          <button
            type="submit"
            className="w-full rounded-xl bg-cyan-400 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300"
          >
            Submit
          </button>
        </form>
      </div>
    </section>
  );
}

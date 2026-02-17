from __future__ import annotations

import re
from abc import ABC, abstractmethod

from backend.models import FilePlanItem, IntentData


class LLMWrapper(ABC):
    @abstractmethod
    async def extract_intent(self, prompt: str) -> IntentData:
        raise NotImplementedError

    @abstractmethod
    async def build_plan(self, prompt: str, intent: IntentData) -> list[FilePlanItem]:
        raise NotImplementedError

    @abstractmethod
    async def generate_files(
        self,
        prompt: str,
        intent: IntentData,
        plan: list[FilePlanItem],
    ) -> dict[str, str]:
        raise NotImplementedError


class MockLLMWrapper(LLMWrapper):
    async def extract_intent(self, prompt: str) -> IntentData:
        lowered = prompt.lower()
        project_type = "service"
        if any(
            token in lowered
            for token in [
                "next",
                "frontend",
                "ui",
                "react",
                "landing page",
                "web app",
                "web page",
                "website",
            ]
        ):
            project_type = "fullstack-web"
        elif any(token in lowered for token in ["cli", "terminal", "command"]):
            project_type = "cli"

        tech_stack = self._extract_stack(lowered)
        features = self._extract_features(prompt)

        if not tech_stack:
            tech_stack = ["Python", "FastAPI"]
            if project_type == "fullstack-web":
                tech_stack.extend(["TypeScript", "Next.js", "Tailwind CSS"])

        constraints = [
            "Use clean architecture",
            "Prefer async I/O where applicable",
            "Ship with runnable defaults",
        ]

        summary = re.sub(r"\s+", " ", prompt).strip()
        return IntentData(
            summary=summary,
            project_type=project_type,
            tech_stack=tech_stack,
            features=features,
            constraints=constraints,
        )

    async def build_plan(self, prompt: str, intent: IntentData) -> list[FilePlanItem]:
        landing_page_mode = self._is_saas_landing_prompt(prompt=prompt, intent=intent)
        plan: list[FilePlanItem] = [
            FilePlanItem(
                path="README.md",
                description="Project overview, setup, and architecture",
                language="markdown",
            )
        ]

        if intent.project_type in {"service", "fullstack-web"}:
            plan.extend(
                [
                    FilePlanItem(
                        path="backend/main.py",
                        description="FastAPI app entrypoint and routes",
                        language="python",
                    ),
                    FilePlanItem(
                        path="backend/requirements.txt",
                        description="Python dependencies",
                        language="text",
                    ),
                ]
            )

        if intent.project_type in {"fullstack-web"}:
            web_files: list[FilePlanItem] = [
                FilePlanItem(
                    path="frontend/package.json",
                    description="Frontend package manifest",
                    language="json",
                ),
                FilePlanItem(
                    path="frontend/app/page.tsx",
                    description="Main UI page",
                    language="typescript",
                ),
            ]
            if landing_page_mode:
                web_files.extend(
                    [
                        FilePlanItem(
                            path="frontend/app/layout.tsx",
                            description="Next.js App Router root layout",
                            language="typescript",
                        ),
                        FilePlanItem(
                            path="frontend/app/globals.css",
                            description="Tailwind CSS directives and global styles",
                            language="css",
                        ),
                        FilePlanItem(
                            path="frontend/components/Hero.tsx",
                            description="Landing page hero section",
                            language="typescript",
                        ),
                        FilePlanItem(
                            path="frontend/components/Pricing.tsx",
                            description="Pricing tiers section",
                            language="typescript",
                        ),
                        FilePlanItem(
                            path="frontend/components/ContactForm.tsx",
                            description="Contact form section",
                            language="typescript",
                        ),
                        FilePlanItem(
                            path="frontend/tailwind.config.ts",
                            description="Tailwind content configuration",
                            language="typescript",
                        ),
                        FilePlanItem(
                            path="frontend/postcss.config.js",
                            description="PostCSS setup for Tailwind CSS",
                            language="javascript",
                        ),
                        FilePlanItem(
                            path="frontend/tsconfig.json",
                            description="TypeScript configuration",
                            language="json",
                        ),
                        FilePlanItem(
                            path="frontend/next-env.d.ts",
                            description="Next.js TypeScript environment declarations",
                            language="typescript",
                        ),
                    ]
                )
            plan.extend(web_files)

        return plan

    async def generate_files(
        self,
        prompt: str,
        intent: IntentData,
        plan: list[FilePlanItem],
    ) -> dict[str, str]:
        files: dict[str, str] = {}
        landing_page_mode = self._is_saas_landing_prompt(prompt=prompt, intent=intent)

        for item in plan:
            if item.path == "README.md":
                files[item.path] = self._render_readme(prompt, intent)
            elif item.path == "backend/main.py":
                files[item.path] = self._render_backend_main()
            elif item.path == "backend/requirements.txt":
                files[item.path] = "fastapi\nuvicorn[standard]\n"
            elif item.path == "frontend/package.json":
                files[item.path] = (
                    self._render_frontend_package_saas()
                    if landing_page_mode
                    else self._render_frontend_package()
                )
            elif item.path == "frontend/app/page.tsx":
                files[item.path] = (
                    self._render_frontend_page_saas()
                    if landing_page_mode
                    else self._render_frontend_page()
                )
            elif item.path == "frontend/app/layout.tsx":
                files[item.path] = self._render_frontend_layout()
            elif item.path == "frontend/app/globals.css":
                files[item.path] = self._render_frontend_globals_css()
            elif item.path == "frontend/components/Hero.tsx":
                files[item.path] = self._render_component_hero()
            elif item.path == "frontend/components/Pricing.tsx":
                files[item.path] = self._render_component_pricing()
            elif item.path == "frontend/components/ContactForm.tsx":
                files[item.path] = self._render_component_contact_form()
            elif item.path == "frontend/tailwind.config.ts":
                files[item.path] = self._render_tailwind_config()
            elif item.path == "frontend/postcss.config.js":
                files[item.path] = self._render_postcss_config()
            elif item.path == "frontend/tsconfig.json":
                files[item.path] = self._render_frontend_tsconfig()
            elif item.path == "frontend/next-env.d.ts":
                files[item.path] = self._render_next_env_types()
            else:
                files[item.path] = self._render_generic(item, intent)

        return files

    def _is_saas_landing_prompt(self, prompt: str, intent: IntentData) -> bool:
        lowered = prompt.lower()
        score = 0
        if "landing page" in lowered:
            score += 2
        if "saas" in lowered:
            score += 1
        if "startup" in lowered:
            score += 1
        if "pricing" in lowered:
            score += 1
        if "contact form" in lowered or "contact" in lowered:
            score += 1
        if "hero" in lowered:
            score += 1
        if intent.project_type == "fullstack-web":
            score += 1
        return score >= 4

    def _extract_stack(self, lowered_prompt: str) -> list[str]:
        candidates = {
            "python": "Python",
            "fastapi": "FastAPI",
            "next.js": "Next.js",
            "next": "Next.js",
            "react": "React",
            "typescript": "TypeScript",
            "tailwind": "Tailwind CSS",
            "docker": "Docker",
        }

        stack: list[str] = []
        for token, label in candidates.items():
            if token in lowered_prompt and label not in stack:
                stack.append(label)
        return stack

    def _extract_features(self, prompt: str) -> list[str]:
        clauses = [segment.strip() for segment in re.split(r"[\n\.;]", prompt) if segment.strip()]
        return clauses[:6] if clauses else ["Deliver base implementation"]

    def _render_readme(self, prompt: str, intent: IntentData) -> str:
        stack = ", ".join(intent.tech_stack)
        features = "\n".join(f"- {feature}" for feature in intent.features)
        return (
            "# Generated Project\n\n"
            f"## Prompt\n{prompt}\n\n"
            f"## Project Type\n{intent.project_type}\n\n"
            f"## Tech Stack\n{stack}\n\n"
            "## Key Features\n"
            f"{features}\n"
        )

    def _render_backend_main(self) -> str:
        return (
            "from fastapi import FastAPI\n\n"
            "app = FastAPI(title='Generated Service')\n\n"
            "@app.get('/health')\n"
            "async def health() -> dict[str, str]:\n"
            "    return {'status': 'ok'}\n"
        )

    def _render_frontend_package(self) -> str:
        return (
            '{\n'
            '  "name": "generated-frontend",\n'
            '  "private": true,\n'
            '  "scripts": {\n'
            '    "dev": "next dev",\n'
            '    "build": "next build",\n'
            '    "start": "next start"\n'
            "  },\n"
            '  "dependencies": {\n'
            '    "next": "14.2.0",\n'
            '    "react": "18.2.0",\n'
            '    "react-dom": "18.2.0"\n'
            "  }\n"
            "}\n"
        )

    def _render_frontend_package_saas(self) -> str:
        return (
            '{\n'
            '  "name": "generated-saas-frontend",\n'
            '  "private": true,\n'
            '  "scripts": {\n'
            '    "dev": "next dev",\n'
            '    "build": "next build",\n'
            '    "start": "next start"\n'
            "  },\n"
            '  "dependencies": {\n'
            '    "next": "14.2.0",\n'
            '    "react": "18.2.0",\n'
            '    "react-dom": "18.2.0"\n'
            "  },\n"
            '  "devDependencies": {\n'
            '    "@types/node": "20.11.30",\n'
            '    "@types/react": "18.2.66",\n'
            '    "@types/react-dom": "18.2.22",\n'
            '    "autoprefixer": "10.4.19",\n'
            '    "postcss": "8.4.38",\n'
            '    "tailwindcss": "3.4.3",\n'
            '    "typescript": "5.4.5"\n'
            "  }\n"
            "}\n"
        )

    def _render_frontend_page(self) -> str:
        return (
            "export default function Page() {\n"
            "  return (\n"
            "    <main className=\"mx-auto max-w-4xl px-6 py-16\">\n"
            "      <h1 className=\"text-3xl font-semibold\">Generated Frontend</h1>\n"
            "      <p className=\"mt-4 text-slate-600\">Customize this page with your product UI.</p>\n"
            "    </main>\n"
            "  );\n"
            "}\n"
        )

    def _render_frontend_page_saas(self) -> str:
        return (
            'import ContactForm from "../components/ContactForm";\n'
            'import Hero from "../components/Hero";\n'
            'import Pricing from "../components/Pricing";\n\n'
            "const features = [\n"
            '  {\n'
            '    title: "Automated Workflows",\n'
            '    description: "Build, deploy, and monitor product flows from one dashboard.",\n'
            "  },\n"
            '  {\n'
            '    title: "Live Analytics",\n'
            '    description: "Track conversion, activation, and retention metrics in real time.",\n'
            "  },\n"
            '  {\n'
            '    title: "Team Collaboration",\n'
            '    description: "Coordinate launches with role-based access and shared project spaces.",\n'
            "  },\n"
            "];\n\n"
            "export default function Page() {\n"
            "  return (\n"
            "    <main className=\"min-h-screen bg-slate-950 text-slate-100\">\n"
            "      <Hero />\n"
            "      <section id=\"features\" className=\"mx-auto max-w-6xl px-6 py-20 sm:px-10 lg:px-12\">\n"
            "        <div className=\"mb-10 max-w-2xl\">\n"
            "          <p className=\"text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300\">Features</p>\n"
            "          <h2 className=\"mt-3 text-3xl font-semibold sm:text-4xl\">Everything your SaaS team needs to ship faster</h2>\n"
            "          <p className=\"mt-4 text-slate-300\">Operate confidently with predictable growth tooling, clear metrics, and built-in collaboration.</p>\n"
            "        </div>\n"
            "        <div className=\"grid gap-6 md:grid-cols-3\">\n"
            "          {features.map((feature) => (\n"
            "            <article\n"
            "              key={feature.title}\n"
            "              className=\"rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-lg shadow-cyan-900/10\"\n"
            "            >\n"
            "              <h3 className=\"text-xl font-semibold\">{feature.title}</h3>\n"
            "              <p className=\"mt-3 text-sm leading-7 text-slate-300\">{feature.description}</p>\n"
            "            </article>\n"
            "          ))}\n"
            "        </div>\n"
            "      </section>\n"
            "      <Pricing />\n"
            "      <ContactForm />\n"
            "      <section className=\"border-t border-slate-800 bg-slate-900/40\">\n"
            "        <div className=\"mx-auto flex max-w-6xl flex-col items-start gap-6 px-6 py-16 sm:px-10 lg:flex-row lg:items-center lg:justify-between lg:px-12\">\n"
            "          <div>\n"
            "            <p className=\"text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300\">Ready to launch</p>\n"
            "            <h2 className=\"mt-3 text-3xl font-semibold\">Turn your roadmap into revenue</h2>\n"
            "          </div>\n"
            "          <a\n"
            "            href=\"#contact\"\n"
            "            className=\"rounded-xl bg-cyan-400 px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300\"\n"
            "          >\n"
            "            Book a live demo\n"
            "          </a>\n"
            "        </div>\n"
            "      </section>\n"
            "    </main>\n"
            "  );\n"
            "}\n"
        )

    def _render_frontend_layout(self) -> str:
        return (
            'import type { Metadata } from "next";\n'
            'import type { ReactNode } from "react";\n'
            'import "./globals.css";\n\n'
            "export const metadata: Metadata = {\n"
            '  title: "SaaS Platform",\n'
            '  description: "Modern SaaS landing page generated by AI Coder",\n'
            "};\n\n"
            "export default function RootLayout({\n"
            "  children,\n"
            "}: Readonly<{\n"
            "  children: ReactNode;\n"
            "}>) {\n"
            "  return (\n"
            "    <html lang=\"en\">\n"
            "      <body>{children}</body>\n"
            "    </html>\n"
            "  );\n"
            "}\n"
        )

    def _render_frontend_globals_css(self) -> str:
        return (
            "@tailwind base;\n"
            "@tailwind components;\n"
            "@tailwind utilities;\n\n"
            ":root {\n"
            "  color-scheme: dark;\n"
            "}\n\n"
            "body {\n"
            "  margin: 0;\n"
            "  min-height: 100vh;\n"
            "  background: radial-gradient(circle at top, #0f172a 0%, #020617 55%, #020617 100%);\n"
            "  color: #e2e8f0;\n"
            "  font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;\n"
            "}\n\n"
            "* {\n"
            "  box-sizing: border-box;\n"
            "}\n"
        )

    def _render_component_hero(self) -> str:
        return (
            "export default function Hero() {\n"
            "  return (\n"
            "    <header className=\"relative overflow-hidden border-b border-slate-800 bg-slate-950/80\">\n"
            "      <div className=\"absolute inset-0 -z-10 bg-[radial-gradient(circle_at_20%_20%,rgba(34,211,238,0.2),transparent_45%)]\" />\n"
            "      <div className=\"mx-auto max-w-6xl px-6 py-24 sm:px-10 lg:px-12\">\n"
            "        <p className=\"inline-flex rounded-full border border-cyan-400/40 bg-cyan-400/10 px-4 py-1 text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300\">\n"
            "          SaaS Growth Platform\n"
            "        </p>\n"
            "        <h1 className=\"mt-8 max-w-3xl text-4xl font-bold leading-tight sm:text-5xl lg:text-6xl\">\n"
            "          Launch faster with a modern operating system for your startup\n"
            "        </h1>\n"
            "        <p className=\"mt-6 max-w-2xl text-lg leading-8 text-slate-300\">\n"
            "          Unify onboarding, analytics, and customer engagement so your team can focus on building products users love.\n"
            "        </p>\n"
            "        <div className=\"mt-10 flex flex-wrap gap-4\">\n"
            "          <a\n"
            "            href=\"#pricing\"\n"
            "            className=\"rounded-xl bg-cyan-400 px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300\"\n"
            "          >\n"
            "            View pricing\n"
            "          </a>\n"
            "          <a\n"
            "            href=\"#contact\"\n"
            "            className=\"rounded-xl border border-slate-700 px-6 py-3 text-sm font-semibold text-slate-100 transition hover:border-slate-500\"\n"
            "          >\n"
            "            Contact sales\n"
            "          </a>\n"
            "        </div>\n"
            "      </div>\n"
            "    </header>\n"
            "  );\n"
            "}\n"
        )

    def _render_component_pricing(self) -> str:
        return (
            "const tiers = [\n"
            "  {\n"
            '    name: "Starter",\n'
            '    price: "$29",\n'
            "    description: \"For solo founders validating product-market fit.\",\n"
            "    features: [\"Up to 3 team members\", \"Basic analytics\", \"Email support\"],\n"
            "  },\n"
            "  {\n"
            '    name: "Growth",\n'
            '    price: "$99",\n'
            "    description: \"For growing teams scaling acquisition and retention.\",\n"
            "    features: [\"Up to 20 team members\", \"Advanced analytics\", \"Automated workflows\"],\n"
            "    highlighted: true,\n"
            "  },\n"
            "  {\n"
            '    name: "Enterprise",\n'
            '    price: "$249",\n'
            "    description: \"For mature SaaS organizations requiring control and security.\",\n"
            "    features: [\"Unlimited seats\", \"Custom integrations\", \"Priority support\"],\n"
            "  },\n"
            "];\n\n"
            "export default function Pricing() {\n"
            "  return (\n"
            "    <section id=\"pricing\" className=\"border-y border-slate-800 bg-slate-900/50\">\n"
            "      <div className=\"mx-auto max-w-6xl px-6 py-20 sm:px-10 lg:px-12\">\n"
            "        <div className=\"mb-10 max-w-2xl\">\n"
            "          <p className=\"text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300\">Pricing</p>\n"
            "          <h2 className=\"mt-3 text-3xl font-semibold sm:text-4xl\">Flexible plans for every growth stage</h2>\n"
            "          <p className=\"mt-4 text-slate-300\">Choose a plan that matches your current momentum and upgrade anytime.</p>\n"
            "        </div>\n"
            "        <div className=\"grid gap-6 md:grid-cols-3\">\n"
            "          {tiers.map((tier) => (\n"
            "            <article\n"
            "              key={tier.name}\n"
            "              className={`rounded-2xl border p-6 ${\n"
            "                tier.highlighted\n"
            "                  ? \"border-cyan-300 bg-cyan-300/10 shadow-xl shadow-cyan-900/20\"\n"
            "                  : \"border-slate-800 bg-slate-950/70\"\n"
            "              }`}\n"
            "            >\n"
            "              <h3 className=\"text-xl font-semibold\">{tier.name}</h3>\n"
            "              <p className=\"mt-2 text-4xl font-bold\">{tier.price}<span className=\"text-base font-medium text-slate-400\">/mo</span></p>\n"
            "              <p className=\"mt-4 text-sm leading-7 text-slate-300\">{tier.description}</p>\n"
            "              <ul className=\"mt-6 space-y-3 text-sm text-slate-200\">\n"
            "                {tier.features.map((feature) => (\n"
            "                  <li key={feature} className=\"flex items-start gap-2\">\n"
            "                    <span className=\"mt-1 inline-block h-2 w-2 rounded-full bg-cyan-300\" />\n"
            "                    <span>{feature}</span>\n"
            "                  </li>\n"
            "                ))}\n"
            "              </ul>\n"
            "              <button\n"
            "                type=\"button\"\n"
            "                className=\"mt-8 w-full rounded-xl bg-slate-100 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-white\"\n"
            "              >\n"
            "                Choose {tier.name}\n"
            "              </button>\n"
            "            </article>\n"
            "          ))}\n"
            "        </div>\n"
            "      </div>\n"
            "    </section>\n"
            "  );\n"
            "}\n"
        )

    def _render_component_contact_form(self) -> str:
        return (
            "export default function ContactForm() {\n"
            "  return (\n"
            "    <section id=\"contact\" className=\"mx-auto max-w-6xl px-6 py-20 sm:px-10 lg:px-12\">\n"
            "      <div className=\"grid gap-10 rounded-2xl border border-slate-800 bg-slate-900/40 p-8 lg:grid-cols-2 lg:p-10\">\n"
            "        <div>\n"
            "          <p className=\"text-sm font-semibold uppercase tracking-[0.2em] text-cyan-300\">Contact</p>\n"
            "          <h2 className=\"mt-3 text-3xl font-semibold\">Talk to our team</h2>\n"
            "          <p className=\"mt-4 text-slate-300\">\n"
            "            Share your goals and we will prepare a tailored rollout plan for your product and team.\n"
            "          </p>\n"
            "        </div>\n"
            "        <form className=\"space-y-5\" action=\"#\" method=\"post\">\n"
            "          <div>\n"
            "            <label htmlFor=\"name\" className=\"mb-2 block text-sm font-medium text-slate-200\">\n"
            "              Name\n"
            "            </label>\n"
            "            <input\n"
            "              id=\"name\"\n"
            "              name=\"name\"\n"
            "              type=\"text\"\n"
            "              required\n"
            "              className=\"w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-slate-100 outline-none transition focus:border-cyan-300\"\n"
            "              placeholder=\"Jane Founder\"\n"
            "            />\n"
            "          </div>\n"
            "          <div>\n"
            "            <label htmlFor=\"email\" className=\"mb-2 block text-sm font-medium text-slate-200\">\n"
            "              Work Email\n"
            "            </label>\n"
            "            <input\n"
            "              id=\"email\"\n"
            "              name=\"email\"\n"
            "              type=\"email\"\n"
            "              required\n"
            "              className=\"w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-slate-100 outline-none transition focus:border-cyan-300\"\n"
            "              placeholder=\"jane@company.com\"\n"
            "            />\n"
            "          </div>\n"
            "          <div>\n"
            "            <label htmlFor=\"message\" className=\"mb-2 block text-sm font-medium text-slate-200\">\n"
            "              Message\n"
            "            </label>\n"
            "            <textarea\n"
            "              id=\"message\"\n"
            "              name=\"message\"\n"
            "              rows={5}\n"
            "              required\n"
            "              className=\"w-full rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-slate-100 outline-none transition focus:border-cyan-300\"\n"
            "              placeholder=\"Tell us about your product and goals.\"\n"
            "            />\n"
            "          </div>\n"
            "          <button\n"
            "            type=\"submit\"\n"
            "            className=\"w-full rounded-xl bg-cyan-400 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300\"\n"
            "          >\n"
            "            Submit\n"
            "          </button>\n"
            "        </form>\n"
            "      </div>\n"
            "    </section>\n"
            "  );\n"
            "}\n"
        )

    def _render_tailwind_config(self) -> str:
        return (
            'import type { Config } from "tailwindcss";\n\n'
            "const config: Config = {\n"
            '  content: ["./app/**/*.{js,ts,jsx,tsx,mdx}", "./components/**/*.{js,ts,jsx,tsx,mdx}"],\n'
            "  theme: {\n"
            "    extend: {},\n"
            "  },\n"
            "  plugins: [],\n"
            "};\n\n"
            "export default config;\n"
        )

    def _render_postcss_config(self) -> str:
        return (
            "module.exports = {\n"
            "  plugins: {\n"
            "    tailwindcss: {},\n"
            "    autoprefixer: {},\n"
            "  },\n"
            "};\n"
        )

    def _render_frontend_tsconfig(self) -> str:
        return (
            "{\n"
            '  "compilerOptions": {\n'
            '    "target": "ES2020",\n'
            '    "lib": ["dom", "dom.iterable", "esnext"],\n'
            '    "allowJs": false,\n'
            '    "skipLibCheck": true,\n'
            '    "strict": true,\n'
            '    "noEmit": true,\n'
            '    "esModuleInterop": true,\n'
            '    "module": "esnext",\n'
            '    "moduleResolution": "bundler",\n'
            '    "resolveJsonModule": true,\n'
            '    "isolatedModules": true,\n'
            '    "jsx": "preserve",\n'
            '    "incremental": true,\n'
            '    "plugins": [{ "name": "next" }]\n'
            "  },\n"
            '  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],\n'
            '  "exclude": ["node_modules"]\n'
            "}\n"
        )

    def _render_next_env_types(self) -> str:
        return (
            "/// <reference types=\"next\" />\n"
            "/// <reference types=\"next/image-types/global\" />\n\n"
            "// NOTE: This file should not be edited manually.\n"
        )

    def _render_generic(self, item: FilePlanItem, intent: IntentData) -> str:
        return (
            f"# {item.path}\n"
            f"# Description: {item.description}\n"
            f"# Project type: {intent.project_type}\n"
        )


def get_llm_wrapper(provider: str) -> LLMWrapper:
    normalized = provider.lower().strip()
    if normalized in {"mock", "local", "demo"}:
        return MockLLMWrapper()
    raise ValueError(f"Unsupported llm_provider '{provider}'")

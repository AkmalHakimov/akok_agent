"use client";

import { FormEvent, useState } from "react";

type PromptFormProps = {
  disabled?: boolean;
  onSubmit: (prompt: string) => Promise<void>;
};

export default function PromptForm({ disabled, onSubmit }: PromptFormProps) {
  const [prompt, setPrompt] = useState("");

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!prompt.trim() || disabled) {
      return;
    }
    await onSubmit(prompt.trim());
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <label className="block text-sm font-medium text-muted">Describe the project</label>
      <textarea
        value={prompt}
        onChange={(event) => setPrompt(event.target.value)}
        rows={5}
        placeholder="Build a CRM dashboard with FastAPI backend, Next.js frontend, and authentication"
        className="w-full rounded-2xl border border-accentSoft bg-panel/70 p-4 text-sm text-ink shadow-pulse outline-none transition focus:border-accent"
      />
      <button
        type="submit"
        disabled={disabled || !prompt.trim()}
        className="rounded-xl bg-accent px-5 py-2.5 text-sm font-semibold text-slate-900 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-40"
      >
        {disabled ? "Submitting..." : "Generate Project"}
      </button>
    </form>
  );
}

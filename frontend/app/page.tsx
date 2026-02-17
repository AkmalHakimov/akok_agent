"use client";

import { useEffect, useMemo, useState } from "react";

import CodeViewer from "@/components/CodeViewer";
import FileTree from "@/components/FileTree";
import ProjectStatus from "@/components/ProjectStatus";
import PromptForm from "@/components/PromptForm";
import {
  GeneratedFile,
  ProjectMeta,
  fetchProject,
  fetchProjectFiles,
  getPreviewStatus,
  regenerateProject,
  startPreview,
  startProject,
  stopPreview
} from "@/lib/api";

const terminalStates = new Set(["completed", "failed"]);

export default function Page() {
  const [projectId, setProjectId] = useState<string | null>(null);
  const [project, setProject] = useState<ProjectMeta | null>(null);
  const [files, setFiles] = useState<GeneratedFile[]>([]);
  const [selectedPath, setSelectedPath] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isRegenerating, setIsRegenerating] = useState(false);
  const [isPreviewPending, setIsPreviewPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selectedContent = useMemo(() => {
    const match = files.find((file) => file.path === selectedPath);
    return match?.content ?? "";
  }, [files, selectedPath]);

  const preview = project?.preview ?? null;
  const previewUrl = preview?.url ?? null;
  const canStartPreview = Boolean(projectId && project?.status === "completed");
  const canStopPreview = Boolean(
    projectId && (preview?.status === "running" || preview?.status === "starting")
  );

  useEffect(() => {
    if (!projectId) {
      return;
    }

    let active = true;
    let timeoutRef: ReturnType<typeof setTimeout> | undefined;

    const poll = async () => {
      if (!active) {
        return;
      }

      try {
        const [meta, generated] = await Promise.all([fetchProject(projectId), fetchProjectFiles(projectId)]);

        if (!active) {
          return;
        }

        setProject(meta);
        setFiles(generated);
        setSelectedPath((current) => {
          if (generated.length === 0) {
            return null;
          }
          if (current && generated.some((file) => file.path === current)) {
            return current;
          }
          return generated[0].path;
        });

        if (!terminalStates.has(meta.status)) {
          timeoutRef = setTimeout(poll, 2000);
        }
      } catch (pollError) {
        if (!active) {
          return;
        }
        setError((pollError as Error).message);
        timeoutRef = setTimeout(poll, 4000);
      }
    };

    void poll();

    return () => {
      active = false;
      if (timeoutRef) {
        clearTimeout(timeoutRef);
      }
    };
  }, [projectId]);

  useEffect(() => {
    if (!projectId || !preview || !["running", "starting"].includes(preview.status)) {
      return;
    }

    let active = true;
    const intervalRef = setInterval(async () => {
      try {
        const nextPreview = await getPreviewStatus(projectId);
        if (!active) {
          return;
        }

        setProject((current) => {
          if (!current) {
            return current;
          }
          return {
            ...current,
            preview: nextPreview
          };
        });
      } catch {
        if (!active) {
          return;
        }
      }
    }, 5000);

    return () => {
      active = false;
      clearInterval(intervalRef);
    };
  }, [projectId, preview?.status]);

  const handleSubmitPrompt = async (prompt: string) => {
    setError(null);
    setIsSubmitting(true);
    setProject(null);
    setFiles([]);
    setSelectedPath(null);

    try {
      const id = await startProject(prompt);
      setProjectId(id);
    } catch (submitError) {
      setError((submitError as Error).message);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleRegenerate = async () => {
    if (!projectId) {
      return;
    }

    setIsRegenerating(true);
    setError(null);
    try {
      if (preview?.status === "running" || preview?.status === "starting") {
        await stopPreview(projectId);
      }
      await regenerateProject(projectId);
      const refreshed = await fetchProject(projectId);
      setProject(refreshed);
    } catch (regenError) {
      setError((regenError as Error).message);
    } finally {
      setIsRegenerating(false);
    }
  };

  const handleStartPreview = async () => {
    if (!projectId) {
      return;
    }

    setIsPreviewPending(true);
    setError(null);
    try {
      const previewMeta = await startPreview(projectId);
      setProject((current) => {
        if (!current) {
          return current;
        }
        return {
          ...current,
          preview: previewMeta
        };
      });
    } catch (previewError) {
      setError((previewError as Error).message);
    } finally {
      setIsPreviewPending(false);
    }
  };

  const handleStopPreview = async () => {
    if (!projectId) {
      return;
    }

    setIsPreviewPending(true);
    setError(null);
    try {
      const previewMeta = await stopPreview(projectId);
      setProject((current) => {
        if (!current) {
          return current;
        }
        return {
          ...current,
          preview: previewMeta
        };
      });
    } catch (previewError) {
      setError((previewError as Error).message);
    } finally {
      setIsPreviewPending(false);
    }
  };

  return (
    <main className="mx-auto max-w-7xl px-6 py-12">
      <header className="mb-8">
        <p className="mb-2 inline-block rounded-full border border-accentSoft bg-panel/50 px-4 py-1 text-xs uppercase tracking-[0.25em] text-muted">
          Educational Agent Architecture
        </p>
        <h1 className="text-4xl font-semibold leading-tight text-white">AI Coder Platform</h1>
        <p className="mt-3 max-w-3xl text-sm text-muted">
          {"Prompt → n8n orchestration → FastAPI multi-stage agent → persisted files → live frontend state."}
        </p>
      </header>

      <section className="grid gap-8 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="space-y-6">
          <div className="rounded-3xl border border-accentSoft bg-panel/60 p-6 shadow-pulse">
            <PromptForm
              onSubmit={handleSubmitPrompt}
              disabled={isSubmitting || isRegenerating || isPreviewPending}
            />
          </div>

          {error && (
            <div className="rounded-xl border border-rose-700/40 bg-rose-900/20 px-4 py-3 text-sm text-rose-200">
              {error}
            </div>
          )}

          <CodeViewer filePath={selectedPath} content={selectedContent} />

          {previewUrl && preview?.status === "running" && (
            <section className="overflow-hidden rounded-2xl border border-accentSoft bg-panel/75">
              <header className="flex items-center justify-between border-b border-accentSoft/50 px-4 py-3 text-xs uppercase tracking-[0.2em] text-muted">
                <span>Live Preview</span>
                <a
                  href={previewUrl}
                  target="_blank"
                  rel="noreferrer"
                  className="text-accent transition hover:text-cyan-300"
                >
                  Open
                </a>
              </header>
              <iframe title="Project Preview" src={previewUrl} className="h-[560px] w-full bg-white" />
            </section>
          )}
        </div>

        <aside className="space-y-4">
          <ProjectStatus project={project} />

          <button
            type="button"
            disabled={!projectId || isRegenerating || isSubmitting || isPreviewPending}
            onClick={handleRegenerate}
            className="w-full rounded-xl border border-accentSoft bg-accentSoft/30 px-4 py-2.5 text-sm font-medium text-cyan-100 transition hover:bg-accentSoft/50 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {isRegenerating ? "Regenerating..." : "Regenerate"}
          </button>

          <section className="rounded-2xl border border-accentSoft bg-panel/70 p-4">
            <div className="mb-3 flex items-center justify-between">
              <span className="text-xs uppercase tracking-[0.22em] text-muted">Preview Runtime</span>
              <span className="rounded-full bg-slate-700 px-2 py-1 text-[10px] font-semibold uppercase text-slate-200">
                {preview?.status ?? "stopped"}
              </span>
            </div>
            <div className="space-y-2 text-xs text-muted">
              <p>{previewUrl || "No runtime URL yet."}</p>
              {preview?.error && <p className="text-rose-300">{preview.error}</p>}
            </div>
            <div className="mt-4 grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={handleStartPreview}
                disabled={!canStartPreview || isPreviewPending}
                className="rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {isPreviewPending ? "Working..." : "Start"}
              </button>
              <button
                type="button"
                onClick={handleStopPreview}
                disabled={!canStopPreview || isPreviewPending}
                className="rounded-lg bg-slate-700 px-3 py-2 text-xs font-semibold text-slate-100 transition hover:bg-slate-600 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Stop
              </button>
            </div>
          </section>

          <FileTree
            files={files.map((file) => file.path)}
            selected={selectedPath}
            onSelect={setSelectedPath}
          />
        </aside>
      </section>
    </main>
  );
}

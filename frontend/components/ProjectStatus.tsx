import { ProjectMeta } from "@/lib/api";

type ProjectStatusProps = {
  project: ProjectMeta | null;
};

const statusStyles: Record<string, string> = {
  created: "bg-slate-700 text-slate-200",
  planning: "bg-sky-900 text-sky-200",
  generating: "bg-amber-900 text-amber-200",
  completed: "bg-emerald-900 text-emerald-200",
  failed: "bg-rose-900 text-rose-200"
};

const previewStatusStyles: Record<string, string> = {
  stopped: "bg-slate-700 text-slate-200",
  starting: "bg-amber-900 text-amber-200",
  running: "bg-emerald-900 text-emerald-200",
  error: "bg-rose-900 text-rose-200"
};

export default function ProjectStatus({ project }: ProjectStatusProps) {
  if (!project) {
    return (
      <div className="rounded-2xl border border-dashed border-accentSoft bg-panel/40 p-4 text-sm text-muted">
        No project started yet.
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-accentSoft bg-panel/70 p-4">
      <div className="mb-3 flex items-center justify-between">
        <span className="text-xs uppercase tracking-[0.22em] text-muted">Project</span>
        <span className={`rounded-full px-3 py-1 text-xs font-semibold ${statusStyles[project.status]}`}>
          {project.status}
        </span>
      </div>
      <div className="space-y-1 text-sm">
        <p>
          <span className="text-muted">ID:</span> {project.project_id}
        </p>
        <p>
          <span className="text-muted">Created:</span> {new Date(project.timestamps.created_at).toLocaleString()}
        </p>
        <p>
          <span className="text-muted">Updated:</span> {new Date(project.timestamps.updated_at).toLocaleString()}
        </p>
        <p className="flex items-center gap-2">
          <span className="text-muted">Preview:</span>
          <span
            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
              previewStatusStyles[project.preview.status]
            }`}
          >
            {project.preview.status}
          </span>
        </p>
      </div>
      {project.errors.length > 0 && (
        <div className="mt-4 rounded-xl border border-rose-700/40 bg-rose-900/20 p-3 text-xs text-rose-200">
          {project.errors.join(" | ")}
        </div>
      )}
    </div>
  );
}

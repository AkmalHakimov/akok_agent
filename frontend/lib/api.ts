export type ProjectStatus = "created" | "planning" | "generating" | "completed" | "failed";
export type PreviewStatus = "stopped" | "starting" | "running" | "error";

export type IntentData = {
  summary: string;
  project_type: string;
  tech_stack: string[];
  features: string[];
  constraints: string[];
};

export type FilePlanItem = {
  path: string;
  description: string;
  language: string;
};

export type ProjectMeta = {
  project_id: string;
  prompt: string;
  intent: IntentData | null;
  plan: FilePlanItem[] | null;
  status: ProjectStatus;
  timestamps: {
    created_at: string;
    updated_at: string;
    completed_at: string | null;
  };
  errors: string[];
  preview: PreviewMeta;
};

export type GeneratedFile = {
  path: string;
  content: string;
};

export type PreviewMeta = {
  status: PreviewStatus;
  port: number | null;
  url: string | null;
  container_name: string | null;
  last_started_at: string | null;
  last_activity_at: string | null;
  error: string | null;
};

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";
const N8N_WEBHOOK_URL =
  process.env.NEXT_PUBLIC_N8N_WEBHOOK_URL ?? "http://localhost:5678/webhook-test/ai-coder";

async function parseResponse<T>(response: Response): Promise<T> {
  let payload: Record<string, unknown> = {};
  try {
    payload = (await response.json()) as Record<string, unknown>;
  } catch {
    payload = {};
  }
  if (!response.ok) {
    const detail = (payload?.detail as string | undefined) || (payload?.error as string | undefined) || "Request failed";
    throw new Error(detail);
  }
  return payload as T;
}

export async function startProject(prompt: string): Promise<string> {
  try {
    const response = await fetch(N8N_WEBHOOK_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt })
    });

    const payload = await parseResponse<Record<string, unknown>>(response);

    const candidate =
      (payload.project_id as string | undefined) ||
      ((payload.project as Record<string, unknown> | undefined)?.project_id as string | undefined) ||
      ((payload.result as Record<string, unknown> | undefined)?.project_id as string | undefined) ||
      ((payload.data as Record<string, unknown> | undefined)?.project_id as string | undefined);

    if (!candidate) {
      throw new Error("Orchestrator did not return project_id");
    }

    return candidate;
  } catch (error) {
    const message = (error as Error).message?.toLowerCase() ?? "";
    const isNetworkFailure =
      message.includes("failed to fetch") ||
      message.includes("networkerror") ||
      message.includes("load failed");
    if (!isNetworkFailure) {
      throw error;
    }
    return startProjectDirect(prompt);
  }
}

export async function fetchProject(projectId: string): Promise<ProjectMeta> {
  const response = await fetch(`${BACKEND_URL}/projects/${projectId}`, { cache: "no-store" });
  const payload = await parseResponse<{ project: ProjectMeta }>(response);
  return payload.project;
}

export async function fetchProjectFiles(projectId: string): Promise<GeneratedFile[]> {
  const response = await fetch(`${BACKEND_URL}/projects/${projectId}/files`, { cache: "no-store" });
  const payload = await parseResponse<{ files: GeneratedFile[] }>(response);
  return payload.files;
}

export async function regenerateProject(
  projectId: string,
  prompt?: string
): Promise<{ generated_files: string[] }> {
  const response = await fetch(`${BACKEND_URL}/agent/regenerate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: projectId, prompt })
  });
  return parseResponse<{ generated_files: string[] }>(response);
}

export async function startPreview(projectId: string): Promise<PreviewMeta> {
  const response = await fetch(`${BACKEND_URL}/agent/preview/start?project_id=${projectId}`, {
    method: "POST"
  });
  const payload = await parseResponse<{ preview: PreviewMeta }>(response);
  return payload.preview;
}

export async function stopPreview(projectId: string): Promise<PreviewMeta> {
  const response = await fetch(`${BACKEND_URL}/agent/preview/stop?project_id=${projectId}`, {
    method: "POST"
  });
  const payload = await parseResponse<{ preview: PreviewMeta }>(response);
  return payload.preview;
}

export async function getPreviewStatus(projectId: string): Promise<PreviewMeta> {
  const response = await fetch(`${BACKEND_URL}/agent/preview/status?project_id=${projectId}`, {
    cache: "no-store"
  });
  const payload = await parseResponse<{ preview: PreviewMeta }>(response);
  return payload.preview;
}

async function startProjectDirect(prompt: string): Promise<string> {
  const createResponse = await fetch(`${BACKEND_URL}/projects`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt })
  });
  const created = await parseResponse<{ project: ProjectMeta }>(createResponse);
  const projectId = created.project.project_id;

  await fetch(`${BACKEND_URL}/agent/intent`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: projectId })
  }).then(parseResponse<Record<string, unknown>>);

  await fetch(`${BACKEND_URL}/agent/plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: projectId })
  }).then(parseResponse<Record<string, unknown>>);

  await fetch(`${BACKEND_URL}/agent/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project_id: projectId })
  }).then(parseResponse<Record<string, unknown>>);

  try {
    await fetch(`${BACKEND_URL}/agent/preview/start?project_id=${projectId}`, {
      method: "POST"
    }).then(parseResponse<Record<string, unknown>>);
  } catch {
    // Keep project usable even if preview cannot be started automatically.
  }

  return projectId;
}

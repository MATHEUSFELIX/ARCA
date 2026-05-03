export type GenerateDashboardRequest = {
  prompt: string;
  connectors: string[];
  connectorParams?: Record<string, Record<string, unknown>>;
};

export type GenerateSlidesRequest = {
  outline: string;
  designSystem?: Record<string, unknown>;
};

import { getBrowserApiBase } from "@/lib/api-base";

function requestUrl(path: string): string {
  const base = getBrowserApiBase();
  if (base) {
    return `${base}${path}`;
  }
  return path;
}

function authHeaders(): Record<string, string> {
  if (typeof window === "undefined") {
    return {};
  }
  const token = window.localStorage.getItem("arca_access_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

function workspaceHeaders(): Record<string, string> {
  if (typeof window === "undefined") {
    return {};
  }
  const workspaceId = window.localStorage.getItem("arca_workspace_id");
  return workspaceId ? { "X-Workspace-Id": workspaceId } : {};
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(requestUrl(path), {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...workspaceHeaders(),
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }

  if (res.status === 204) {
    return undefined as T;
  }

  return (await res.json()) as T;
}

async function requestForm<T>(path: string, formData: FormData, init?: RequestInit): Promise<T> {
  const res = await fetch(requestUrl(path), {
    ...init,
    body: formData,
    headers: {
      ...authHeaders(),
      ...workspaceHeaders(),
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }

  return (await res.json()) as T;
}

export async function generateDashboard(payload: GenerateDashboardRequest) {
  return request<{ html: string; model: string; fallbackUsed: boolean }>(
    "/api/v1/generate/dashboard",
    { method: "POST", body: JSON.stringify(payload) }
  );
}

export async function generateSlides(payload: GenerateSlidesRequest) {
  return request<{ html: string; model: string; fallbackUsed: boolean }>(
    "/api/v1/generate/slides",
    { method: "POST", body: JSON.stringify(payload) }
  );
}

export async function getHealth() {
  return request<{ status: string; version: string }>("/health");
}

export async function devLogin(email: string, name: string) {
  return request<{
    access_token: string;
    token_type: string;
    user: { id: string; email: string; name: string };
    workspaces: Array<{ id: string; name: string; role: string }>;
    default_workspace_id: string | null;
  }>("/api/v1/auth/dev-login", {
    method: "POST",
    body: JSON.stringify({ email, name })
  });
}

export async function listArtifacts() {
  return request<Array<{ id: string; name: string; kind: string }>>("/api/v1/artifacts");
}

export async function createArtifact(payload: {
  name: string;
  kind: "dashboard" | "slides";
  html: string;
  promptUsed: string;
  workspaceId?: string;
}) {
  return request<{ id: string; name: string; kind: string }>("/api/v1/artifacts", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export async function listWorkspaces() {
  return request<Array<{ id: string; name: string; role: string }>>("/api/v1/workspaces");
}

export async function listWorkspaceMembers() {
  return request<Array<{ id: string; email: string; name: string; role: string; isOwner: boolean }>>(
    "/api/v1/workspaces/members"
  );
}

export async function addWorkspaceMember(payload: {
  email: string;
  name: string;
  role: "viewer" | "editor" | "admin";
}) {
  return request<{ id: string; email: string; name: string; role: string; isOwner: boolean }>(
    "/api/v1/workspaces/members",
    {
      method: "POST",
      body: JSON.stringify(payload)
    }
  );
}

export async function updateWorkspaceMemberRole(
  memberId: string,
  payload: { role: "viewer" | "editor" | "admin" }
) {
  return request<{ id: string; email: string; name: string; role: string; isOwner: boolean }>(
    `/api/v1/workspaces/members/${memberId}`,
    {
      method: "PATCH",
      body: JSON.stringify(payload)
    }
  );
}

export async function removeWorkspaceMember(memberId: string) {
  return request<void>(`/api/v1/workspaces/members/${memberId}`, {
    method: "DELETE"
  });
}

export async function listAuditLogs() {
  return request<{
    items: Array<{
      id: string;
      workspaceId: string;
      actorUserId: string;
      action: string;
      targetType: string;
      targetId: string;
      details: string;
      createdAt: string;
    }>;
    page: number;
    pageSize: number;
    total: number;
    totalPages: number;
  }>("/api/v1/audit-logs");
}

export async function listAuditLogsFiltered(params: {
  action?: string;
  targetType?: string;
  page?: number;
  pageSize?: number;
}) {
  const searchParams = new URLSearchParams();
  if (params.action) searchParams.set("action", params.action);
  if (params.targetType) searchParams.set("targetType", params.targetType);
  if (params.page) searchParams.set("page", String(params.page));
  if (params.pageSize) searchParams.set("pageSize", String(params.pageSize));
  const query = searchParams.toString();
  return request<{
    items: Array<{
      id: string;
      workspaceId: string;
      actorUserId: string;
      action: string;
      targetType: string;
      targetId: string;
      details: string;
      createdAt: string;
    }>;
    page: number;
    pageSize: number;
    total: number;
    totalPages: number;
  }>(`/api/v1/audit-logs${query ? `?${query}` : ""}`);
}

export async function listArtifactVersions(artifactId: string) {
  return request<Array<{ id: string; createdAt: string; promptUsed: string }>>(
    `/api/v1/artifacts/${artifactId}/versions`
  );
}

export async function restoreArtifactVersion(artifactId: string, versionId: string) {
  return request<{ id: string; createdAt: string; promptUsed: string }>(
    `/api/v1/artifacts/${artifactId}/restore/${versionId}`,
    { method: "POST" }
  );
}

export type ArtifactShareListItem = {
  shareId: string;
  shareUrl: string;
  expiresAt: string;
  revoked: boolean;
  expired: boolean;
  createdAt: string;
};

export async function listArtifactShares(artifactId: string) {
  return request<ArtifactShareListItem[]>(`/api/v1/artifacts/${artifactId}/shares`);
}

export async function createArtifactShare(artifactId: string) {
  return request<{ shareId: string; token: string; shareUrl: string; expiresAt: string }>(
    `/api/v1/artifacts/${artifactId}/share`,
    { method: "POST" }
  );
}

export async function revokeArtifactShare(artifactId: string, shareId: string) {
  return request<void>(`/api/v1/artifacts/${artifactId}/shares/${shareId}`, {
    method: "DELETE"
  });
}

export async function revokeAllArtifactShares(artifactId: string) {
  return request<void>(`/api/v1/artifacts/${artifactId}/shares`, {
    method: "DELETE"
  });
}

export type UploadedDataset = {
  id: string;
  fileName: string;
  contentType: string;
  sizeBytes: number;
  format: string;
  uploadedAt: string;
  preview: Record<string, unknown>;
};

export async function listUploadedDatasets() {
  return request<UploadedDataset[]>("/api/v1/connectors/uploads");
}

export async function uploadDataset(file: File) {
  const form = new FormData();
  form.append("file", file);
  return requestForm<UploadedDataset>("/api/v1/connectors/uploads", form, {
    method: "POST"
  });
}

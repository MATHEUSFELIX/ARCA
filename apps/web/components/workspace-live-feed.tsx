"use client";

import { useEffect, useMemo, useState } from "react";

type RealtimeEvent = {
  type: string;
  ts?: string;
  label?: string;
  color?: string;
  [key: string]: unknown;
};

function eventLabel(type: string): string {
  const labels: Record<string, string> = {
    "artifact.created": "Artifact criado",
    "artifact.version.restored": "Versão restaurada",
    "artifact.share.created": "Link de compartilhamento criado",
    "artifact.share.revoked": "Link de compartilhamento revogado",
    "artifact.share.revoke_all": "Todos os links do artifact foram revogados",
    "workspace.member.added": "Membro adicionado ao workspace",
    "workspace.member.updated": "Membro atualizado",
    "workspace.member.removed": "Membro removido"
  };
  return labels[type] ?? type;
}

function eventColor(type: string): string {
  if (type.includes("error")) return "bg-red-100 text-red-700";
  if (type.includes("share")) return "bg-amber-100 text-amber-700";
  if (type.includes("restored")) return "bg-blue-100 text-blue-700";
  if (type.includes("member")) return "bg-violet-100 text-violet-700";
  return "bg-emerald-100 text-emerald-700";
}

export function WorkspaceLiveFeed() {
  const [events, setEvents] = useState<RealtimeEvent[]>([]);
  const [toasts, setToasts] = useState<RealtimeEvent[]>([]);
  const [status, setStatus] = useState<"idle" | "connected" | "error">("idle");

  const wsUrl = useMemo(() => {
    if (typeof window === "undefined") return null;
    const token = window.localStorage.getItem("arca_access_token");
    const workspaceId = window.localStorage.getItem("arca_workspace_id");
    if (!token || !workspaceId) return null;
    const base = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000")
      .replace("http://", "ws://")
      .replace("https://", "wss://");
    return `${base}/api/v1/ws/workspaces/${workspaceId}?token=${encodeURIComponent(token)}`;
  }, []);

  useEffect(() => {
    if (!wsUrl) return;
    const ws = new WebSocket(wsUrl);
    ws.onopen = () => {
      setStatus("connected");
      ws.send("ping");
    };
    ws.onerror = () => setStatus("error");
    ws.onmessage = (event) => {
      try {
        const parsed = JSON.parse(event.data) as RealtimeEvent;
        const enriched: RealtimeEvent = {
          ...parsed,
          ts: new Date().toISOString(),
          label: eventLabel(parsed.type),
          color: eventColor(parsed.type)
        };
        setEvents((prev) => [enriched, ...prev].slice(0, 20));
        setToasts((prev) => [enriched, ...prev].slice(0, 3));
        window.setTimeout(() => {
          setToasts((prev) => prev.filter((x) => x.ts !== enriched.ts));
        }, 3000);
      } catch {
        // Ignore malformed payload.
      }
    };
    ws.onclose = () => {
      setStatus("idle");
    };
    return () => {
      ws.close();
    };
  }, [wsUrl]);

  return (
    <div className="relative rounded-xl border border-neutral-200 bg-white p-4">
      {toasts.length > 0 ? (
        <div className="pointer-events-none absolute right-2 top-2 z-10 flex w-72 flex-col gap-1">
          {toasts.map((toast, idx) => (
            <div
              key={`${toast.type}-${toast.ts}-${idx}`}
              className="rounded border border-neutral-200 bg-white/95 px-2 py-1 text-xs shadow"
            >
              <span className={`rounded px-1.5 py-0.5 text-[10px] ${String(toast.color ?? "")}`}>
                {toast.label}
              </span>
              {"artifactId" in toast ? (
                <p className="mt-1 text-[10px] text-neutral-600">
                  artifact: {String(toast.artifactId)}
                </p>
              ) : null}
            </div>
          ))}
        </div>
      ) : null}
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-sm font-semibold">Realtime Feed</h2>
        <span className="text-xs text-neutral-600">
          {status === "connected" ? "conectado" : status === "error" ? "erro" : "inativo"}
        </span>
      </div>
      {events.length === 0 ? (
        <p className="text-xs text-neutral-500">Sem eventos no momento.</p>
      ) : (
        <ul className="space-y-1">
          {events.map((entry, idx) => (
            <li key={`${entry.type}-${idx}`} className="rounded border border-neutral-200 px-2 py-1 text-xs">
              <div className="flex items-center justify-between">
                <span className={`rounded px-1.5 py-0.5 text-[10px] ${String(entry.color ?? "")}`}>
                  {entry.label}
                </span>
                <span className="text-[10px] text-neutral-500">
                  {entry.ts ? new Date(String(entry.ts)).toLocaleTimeString() : ""}
                </span>
              </div>
              {"artifactId" in entry ? (
                <p className="mt-1 text-[10px] text-neutral-600">artifact: {String(entry.artifactId)}</p>
              ) : null}
              {"actorUserId" in entry ? (
                <p className="text-[10px] text-neutral-500">ator: {String(entry.actorUserId)}</p>
              ) : null}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

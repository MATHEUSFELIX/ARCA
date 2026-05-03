"use client";

import { useState } from "react";
import { devLogin, listWorkspaces } from "@/lib/api";

type DevAuthProps = {
  onAuthenticated?: () => void;
};

export function DevAuth({ onAuthenticated }: DevAuthProps) {
  const [email, setEmail] = useState("admin@arca.dev");
  const [name, setName] = useState("ARCA Admin");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [workspaceId, setWorkspaceId] = useState("");

  const notifyWorkspaceChanged = () => {
    window.dispatchEvent(new Event("arca:workspace-changed"));
  };

  const login = async () => {
    setLoading(true);
    setError("");
    try {
      const result = await devLogin(email, name);
      window.localStorage.setItem("arca_access_token", result.access_token);
      window.localStorage.setItem("arca_user_id", result.user.id);
      if (result.default_workspace_id) {
        window.localStorage.setItem("arca_workspace_id", result.default_workspace_id);
        setWorkspaceId(result.default_workspace_id);
      }
      notifyWorkspaceChanged();
      onAuthenticated?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha de login.");
    } finally {
      setLoading(false);
    }
  };

  const refreshWorkspace = async () => {
    try {
      const workspaces = await listWorkspaces();
      if (workspaces.length > 0) {
        const selected = workspaceId || workspaces[0].id;
        window.localStorage.setItem("arca_workspace_id", selected);
        setWorkspaceId(selected);
        notifyWorkspaceChanged();
        onAuthenticated?.();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar workspaces.");
    }
  };

  const onWorkspaceChange = (value: string) => {
    setWorkspaceId(value);
    window.localStorage.setItem("arca_workspace_id", value);
    notifyWorkspaceChanged();
    onAuthenticated?.();
  };

  return (
    <div className="rounded-md border border-neutral-300 bg-white p-4">
      <h3 className="text-sm font-semibold">Dev Login</h3>
      <p className="mt-1 text-xs text-neutral-600">
        Use um token local para testar rotas protegidas na fase de desenvolvimento.
      </p>
      <div className="mt-3 grid gap-2 md:grid-cols-2">
        <input
          className="rounded-md border border-neutral-300 px-3 py-2 text-sm"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="email"
        />
        <input
          className="rounded-md border border-neutral-300 px-3 py-2 text-sm"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="nome"
        />
      </div>
      <div className="mt-3">
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={login}
            disabled={loading}
            className="rounded-md bg-neutral-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
          >
            {loading ? "Entrando..." : "Entrar"}
          </button>
          <button
            onClick={refreshWorkspace}
            className="rounded-md border border-neutral-300 px-3 py-2 text-xs"
          >
            Carregar workspaces
          </button>
          <input
            className="rounded-md border border-neutral-300 px-3 py-2 text-xs"
            value={workspaceId}
            onChange={(e) => onWorkspaceChange(e.target.value)}
            placeholder="workspace id ativo"
          />
        </div>
      </div>
      {error ? <p className="mt-2 text-xs text-red-600">{error}</p> : null}
    </div>
  );
}

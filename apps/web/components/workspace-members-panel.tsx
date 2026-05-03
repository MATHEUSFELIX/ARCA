"use client";

import { useEffect, useState } from "react";
import {
  addWorkspaceMember,
  listWorkspaceMembers,
  removeWorkspaceMember,
  updateWorkspaceMemberRole
} from "@/lib/api";

type WorkspaceMember = {
  id: string;
  email: string;
  name: string;
  role: string;
  isOwner: boolean;
};

const ROLE_OPTIONS: Array<"viewer" | "editor" | "admin"> = ["viewer", "editor", "admin"];

export function WorkspaceMembersPanel() {
  const [members, setMembers] = useState<WorkspaceMember[]>([]);
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [role, setRole] = useState<"viewer" | "editor" | "admin">("viewer");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [busyMemberId, setBusyMemberId] = useState<string>("");
  const [currentUserId, setCurrentUserId] = useState<string>("");
  const [confirmRemoveId, setConfirmRemoveId] = useState<string>("");
  const adminCount = members.filter((member) => member.role === "admin").length;

  const refreshMembers = async () => {
    try {
      setError("");
      const list = await listWorkspaceMembers();
      setMembers(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar membros.");
      setMembers([]);
    }
  };

  useEffect(() => {
    const userId = window.localStorage.getItem("arca_user_id") ?? "";
    setCurrentUserId(userId);
    void refreshMembers();

    const onWorkspaceChanged = () => {
      const refreshedUserId = window.localStorage.getItem("arca_user_id") ?? "";
      setCurrentUserId(refreshedUserId);
      setConfirmRemoveId("");
      void refreshMembers();
    };
    window.addEventListener("arca:workspace-changed", onWorkspaceChanged);
    return () => {
      window.removeEventListener("arca:workspace-changed", onWorkspaceChanged);
    };
  }, []);

  const guardReason = (member: WorkspaceMember): string | null => {
    if (member.id === currentUserId) {
      return "Você não pode alterar ou remover seu próprio usuário por esta tela.";
    }
    if (member.isOwner) {
      return "O owner do workspace não pode ser alterado/removido.";
    }
    if (member.role === "admin" && adminCount <= 1) {
      return "O workspace precisa manter pelo menos um admin.";
    }
    return null;
  };

  const onInvite = async () => {
    if (!email.trim() || !name.trim()) {
      setError("Informe nome e email para adicionar membro.");
      return;
    }
    setLoading(true);
    setError("");
    setStatus("");
    try {
      const created = await addWorkspaceMember({ email, name, role });
      setStatus(`Membro adicionado: ${created.email}`);
      setEmail("");
      setName("");
      await refreshMembers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao adicionar membro.");
    } finally {
      setLoading(false);
    }
  };

  const onChangeRole = async (memberId: string, nextRole: "viewer" | "editor" | "admin") => {
    setBusyMemberId(memberId);
    setError("");
    setStatus("");
    try {
      const updated = await updateWorkspaceMemberRole(memberId, { role: nextRole });
      setStatus(`Role atualizado: ${updated.email} -> ${updated.role}`);
      await refreshMembers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao atualizar role.");
    } finally {
      setBusyMemberId("");
    }
  };

  const onRemoveConfirmed = async (memberId: string) => {
    setBusyMemberId(memberId);
    setError("");
    setStatus("");
    try {
      await removeWorkspaceMember(memberId);
      setStatus("Membro removido do workspace.");
      setConfirmRemoveId("");
      await refreshMembers();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao remover membro.");
    } finally {
      setBusyMemberId("");
    }
  };

  return (
    <div data-testid="workspace-members-panel" className="rounded-xl border border-neutral-200 bg-white p-4">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-sm font-semibold">Workspace Members</h2>
        <button onClick={refreshMembers} className="rounded border border-neutral-300 px-2 py-1 text-xs">
          Atualizar
        </button>
      </div>
      <div className="mb-3 grid gap-2 md:grid-cols-4">
        <input
          data-testid="workspace-member-name-input"
          className="rounded border border-neutral-300 px-2 py-1 text-xs"
          placeholder="Nome"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <input
          data-testid="workspace-member-email-input"
          className="rounded border border-neutral-300 px-2 py-1 text-xs"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <select
          data-testid="workspace-member-role-select"
          className="rounded border border-neutral-300 px-2 py-1 text-xs"
          value={role}
          onChange={(e) => setRole(e.target.value as "viewer" | "editor" | "admin")}
        >
          {ROLE_OPTIONS.map((option) => (
            <option key={option} value={option}>
              {option}
            </option>
          ))}
        </select>
        <button
          data-testid="workspace-member-add-button"
          onClick={onInvite}
          disabled={loading}
          className="rounded border border-neutral-300 px-2 py-1 text-xs disabled:opacity-50"
        >
          {loading ? "Adicionando..." : "Adicionar"}
        </button>
      </div>
      {status ? <p className="mb-2 text-xs text-green-700">{status}</p> : null}
      {error ? <p className="mb-2 text-xs text-red-600">{error}</p> : null}
      {members.length === 0 ? (
        <p className="text-xs text-neutral-500">Sem membros carregados.</p>
      ) : (
        <ul className="space-y-1">
          {members.map((member) => (
            <li
              key={member.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded border border-neutral-200 px-2 py-1 text-xs"
            >
              <span className="font-medium">
                {member.name} • {member.email}
              </span>
              <div className="flex items-center gap-2">
                {member.isOwner ? (
                  <span
                    data-testid={`workspace-member-owner-badge-${member.id}`}
                    className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] text-amber-700"
                  >
                    owner
                  </span>
                ) : null}
                {member.role === "admin" ? (
                  <span className="rounded bg-violet-100 px-1.5 py-0.5 text-[10px] text-violet-700">
                    admin
                  </span>
                ) : null}
                {guardReason(member) ? (
                  <span className="text-[10px] text-neutral-500">{guardReason(member)}</span>
                ) : null}
                <select
                  data-testid={`workspace-member-role-row-${member.id}`}
                  title={guardReason(member) ?? ""}
                  className="rounded border border-neutral-300 px-2 py-1 text-xs"
                  value={member.role}
                  onChange={(e) =>
                    void onChangeRole(member.id, e.target.value as "viewer" | "editor" | "admin")
                  }
                  disabled={busyMemberId === member.id || Boolean(guardReason(member))}
                >
                  {ROLE_OPTIONS.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </select>
                {confirmRemoveId === member.id ? (
                  <div className="flex items-center gap-1">
                    <button
                      data-testid={`workspace-member-confirm-remove-row-${member.id}`}
                      className="rounded border border-red-400 px-2 py-1 text-xs text-red-700"
                      onClick={() => void onRemoveConfirmed(member.id)}
                      disabled={busyMemberId === member.id}
                    >
                      Confirmar
                    </button>
                    <button
                      data-testid={`workspace-member-cancel-remove-row-${member.id}`}
                      className="rounded border border-neutral-300 px-2 py-1 text-xs"
                      onClick={() => setConfirmRemoveId("")}
                      disabled={busyMemberId === member.id}
                    >
                      Cancelar
                    </button>
                  </div>
                ) : (
                  <button
                    data-testid={`workspace-member-remove-row-${member.id}`}
                    title={guardReason(member) ?? ""}
                    className="rounded border border-red-300 px-2 py-1 text-xs text-red-700 disabled:opacity-50"
                    onClick={() => setConfirmRemoveId(member.id)}
                    disabled={busyMemberId === member.id || Boolean(guardReason(member))}
                  >
                    Remover
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

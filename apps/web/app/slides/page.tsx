"use client";

import { useState } from "react";
import { AuditLogPanel } from "@/components/audit-log-panel";
import { DevAuth } from "@/components/dev-auth";
import { IframeViewer } from "@/components/iframe-viewer";
import { PromptBox } from "@/components/prompt-box";
import { WorkspaceMembersPanel } from "@/components/workspace-members-panel";
import { WorkspaceLiveFeed } from "@/components/workspace-live-feed";
import {
  createArtifact,
  createArtifactShare,
  generateSlides,
  listArtifacts,
  listArtifactShares,
  listArtifactVersions,
  restoreArtifactVersion,
  revokeAllArtifactShares,
  revokeArtifactShare,
  type ArtifactShareListItem
} from "@/lib/api";

function shareUsable(s: ArtifactShareListItem) {
  return !s.revoked && !s.expired;
}

export default function SlidesPage() {
  const [outline, setOutline] = useState("");
  const [loading, setLoading] = useState(false);
  const [html, setHtml] = useState("");
  const [meta, setMeta] = useState<string>("");
  const [error, setError] = useState<string>("");
  const [saveName, setSaveName] = useState("Slides ARCA");
  const [savedId, setSavedId] = useState<string>("");
  const [artifacts, setArtifacts] = useState<Array<{ id: string; name: string; kind: string }>>([]);
  const [versionsByArtifact, setVersionsByArtifact] = useState<
    Record<string, Array<{ id: string; createdAt: string; promptUsed: string }>>
  >({});
  const [confirmRestoreKey, setConfirmRestoreKey] = useState<string>("");
  const [sharesByArtifact, setSharesByArtifact] = useState<Record<string, ArtifactShareListItem[]>>({});
  const [confirmRevokeShareKey, setConfirmRevokeShareKey] = useState<string>("");
  const [confirmRevokeAllFor, setConfirmRevokeAllFor] = useState<string>("");

  const refreshArtifacts = async () => {
    try {
      const list = await listArtifacts();
      const filtered = list.filter((x) => x.kind === "slides");
      setArtifacts(filtered);
      if (filtered.length === 0) {
        setSharesByArtifact({});
        return;
      }
      const shareRows = await Promise.all(
        filtered.map(async (a) => {
          try {
            return [a.id, await listArtifactShares(a.id)] as const;
          } catch {
            return [a.id, []] as const;
          }
        })
      );
      setSharesByArtifact(() => {
        const next: Record<string, ArtifactShareListItem[]> = {};
        for (const [id, shares] of shareRows) {
          next[id] = [...shares];
        }
        return next;
      });
    } catch {
      setArtifacts([]);
      setSharesByArtifact({});
    }
  };

  const onSave = async () => {
    if (!html) return;
    setError("");
    try {
      const saved = await createArtifact({
        name: saveName,
        kind: "slides",
        html,
        promptUsed: outline
      });
      setSavedId(saved.id);
      await refreshArtifacts();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar artifact.");
    }
  };

  const refreshShares = async (artifactId: string) => {
    const shares = await listArtifactShares(artifactId);
    setSharesByArtifact((prev) => ({ ...prev, [artifactId]: shares }));
  };

  const onLoadVersions = async (artifactId: string) => {
    try {
      const [versions] = await Promise.all([
        listArtifactVersions(artifactId),
        refreshShares(artifactId)
      ]);
      setVersionsByArtifact((prev) => ({ ...prev, [artifactId]: versions }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao listar versões/links.");
    }
  };

  const onRestore = async (artifactId: string, versionId: string) => {
    try {
      await restoreArtifactVersion(artifactId, versionId);
      setConfirmRestoreKey("");
      await onLoadVersions(artifactId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao restaurar versão.");
    }
  };

  const onShare = async (artifactId: string) => {
    try {
      const share = await createArtifactShare(artifactId);
      const absolute = `${window.location.origin}${share.shareUrl}`;
      try {
        await navigator.clipboard.writeText(absolute);
      } catch {
        // Clipboard may be unavailable in some browsers/test contexts.
      }
      setConfirmRevokeShareKey("");
      setMeta(`Link copiado: ${absolute}`);
      try {
        await refreshShares(artifactId);
      } catch {
        // ignore
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao compartilhar artifact.");
    }
  };

  const onRevokeShare = async (artifactId: string, shareId: string) => {
    try {
      await revokeArtifactShare(artifactId, shareId);
      setConfirmRevokeShareKey("");
      await refreshShares(artifactId);
      setMeta("Link de compartilhamento revogado.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao revogar link.");
    }
  };

  const onRevokeAllShares = async (artifactId: string) => {
    try {
      await revokeAllArtifactShares(artifactId);
      setConfirmRevokeAllFor("");
      await refreshShares(artifactId);
      setMeta("Todos os links ativos foram revogados.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao revogar links.");
    }
  };

  const onGenerate = async () => {
    if (!outline.trim()) {
      setError("Informe um outline para gerar os slides.");
      return;
    }

    setError("");
    setLoading(true);
    try {
      const result = await generateSlides({ outline });
      setHtml(result.html);
      setMeta(`Modelo: ${result.model} | fallback: ${result.fallbackUsed ? "sim" : "nao"}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao gerar slides.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="space-y-6">
      <h1 className="text-2xl font-semibold">Slide Builder</h1>
      <DevAuth onAuthenticated={refreshArtifacts} />
      <div className="grid gap-4 md:grid-cols-2">
        <WorkspaceLiveFeed />
        <AuditLogPanel />
      </div>
      <WorkspaceMembersPanel />
      <div className="rounded-xl border border-neutral-200 bg-white p-4">
        <PromptBox
          value={outline}
          onChange={setOutline}
          placeholder="Ex: Abertura, contexto, problema, analise, recomendacoes e proximos passos."
        />
        <div className="mt-4 flex items-center gap-3">
          <button
            onClick={onGenerate}
            disabled={loading}
            className="rounded-md bg-mcOrange px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
          >
            {loading ? "Gerando..." : "Gerar slides"}
          </button>
          {meta ? <span className="text-xs text-neutral-600">{meta}</span> : null}
        </div>
        <div className="mt-3 flex items-center gap-3">
          <input
            className="rounded-md border border-neutral-300 px-3 py-2 text-sm"
            value={saveName}
            onChange={(e) => setSaveName(e.target.value)}
            placeholder="Nome do artifact"
          />
          <button
            onClick={onSave}
            disabled={!html}
            className="rounded-md border border-neutral-300 px-4 py-2 text-sm disabled:opacity-50"
          >
            Salvar
          </button>
          {savedId ? <span className="text-xs text-green-700">Salvo: {savedId}</span> : null}
        </div>
        {error ? <p className="mt-3 text-sm text-red-600">{error}</p> : null}
      </div>
      <div className="rounded-xl border border-neutral-200 bg-white p-4">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold">Biblioteca (slides)</h2>
          <button
            onClick={refreshArtifacts}
            className="rounded-md border border-neutral-300 px-3 py-1 text-xs"
          >
            Atualizar
          </button>
        </div>
        {artifacts.length === 0 ? (
          <p className="text-xs text-neutral-500">Sem artifacts no momento.</p>
        ) : (
          <ul className="space-y-2">
            {artifacts.map((item) => (
              <li key={item.id} className="rounded-md border border-neutral-200 px-3 py-2 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span>{item.name}</span>
                  <div className="flex gap-2">
                    <button
                      onClick={() => onLoadVersions(item.id)}
                      className="rounded border border-neutral-300 px-2 py-1 text-xs"
                    >
                      Versões
                    </button>
                    <button
                      onClick={() => onShare(item.id)}
                      className="rounded border border-neutral-300 px-2 py-1 text-xs"
                    >
                      Compartilhar
                    </button>
                  </div>
                </div>
                {item.id in sharesByArtifact ? (
                  <div className="mt-2 space-y-1 border-t border-neutral-200 pt-2">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-medium text-neutral-600">
                      <span>Links públicos</span>
                      {(sharesByArtifact[item.id] ?? []).some(shareUsable) ? (
                        confirmRevokeAllFor === item.id ? (
                          <div className="flex items-center gap-1">
                            <button
                              data-testid={`slides-confirm-revoke-all-shares-${item.id}`}
                              type="button"
                              onClick={() => onRevokeAllShares(item.id)}
                              className="rounded border border-amber-600 px-2 py-0.5 text-amber-800"
                            >
                              Confirmar revogar todos
                            </button>
                            <button
                              data-testid={`slides-cancel-revoke-all-shares-${item.id}`}
                              type="button"
                              onClick={() => setConfirmRevokeAllFor("")}
                              className="rounded border border-neutral-300 px-2 py-0.5"
                            >
                              Cancelar
                            </button>
                          </div>
                        ) : (
                          <button
                            data-testid={`slides-revoke-all-shares-${item.id}`}
                            type="button"
                            title="Revoga todos os links ainda válidos deste artifact"
                            onClick={() => setConfirmRevokeAllFor(item.id)}
                            className="rounded border border-amber-500 px-2 py-0.5 text-amber-900"
                          >
                            Revogar todos ativos
                          </button>
                        )
                      ) : null}
                    </div>
                    {(sharesByArtifact[item.id] ?? []).length === 0 ? (
                      <p className="text-xs text-neutral-500">Nenhum link ainda. Use Compartilhar.</p>
                    ) : (
                      (sharesByArtifact[item.id] ?? []).map((sh) => {
                        const usable = shareUsable(sh);
                        const label = sh.revoked ? "revogado" : sh.expired ? "expirado" : "ativo";
                        const rowKey = `${item.id}:${sh.shareId}`;
                        return (
                          <div
                            key={sh.shareId}
                            className="flex flex-wrap items-center justify-between gap-2 text-xs text-neutral-700"
                          >
                            <span className="max-w-[200px] truncate" title={sh.shareUrl}>
                              {new Date(sh.createdAt).toLocaleString()} · {label}
                            </span>
                            {usable ? (
                              confirmRevokeShareKey === rowKey ? (
                                <div className="flex items-center gap-1">
                                  <button
                                    data-testid={`slides-confirm-revoke-share-${item.id}-${sh.shareId}`}
                                    type="button"
                                    onClick={() => onRevokeShare(item.id, sh.shareId)}
                                    className="rounded border border-amber-600 px-2 py-0.5 text-amber-800"
                                  >
                                    Confirmar
                                  </button>
                                  <button
                                    data-testid={`slides-cancel-revoke-share-${item.id}-${sh.shareId}`}
                                    type="button"
                                    onClick={() => setConfirmRevokeShareKey("")}
                                    className="rounded border border-neutral-300 px-2 py-0.5"
                                  >
                                    Cancelar
                                  </button>
                                </div>
                              ) : (
                                <button
                                  data-testid={`slides-revoke-share-${item.id}-${sh.shareId}`}
                                  type="button"
                                  title="Este link deixará de funcionar"
                                  onClick={() => setConfirmRevokeShareKey(rowKey)}
                                  className="rounded border border-amber-500 px-2 py-0.5 text-amber-900"
                                >
                                  Revogar
                                </button>
                              )
                            ) : null}
                          </div>
                        );
                      })
                    )}
                  </div>
                ) : null}
                {(versionsByArtifact[item.id] ?? []).length > 0 ? (
                  <div className="mt-2 space-y-1 border-t border-neutral-200 pt-2">
                    {versionsByArtifact[item.id].map((version) => (
                      <div key={version.id} className="flex items-center justify-between text-xs">
                        <span>{new Date(version.createdAt).toLocaleString()}</span>
                        {confirmRestoreKey === `${item.id}:${version.id}` ? (
                          <div className="flex items-center gap-1">
                            <button
                              data-testid={`slides-confirm-restore-${item.id}-${version.id}`}
                              onClick={() => onRestore(item.id, version.id)}
                              className="rounded border border-blue-400 px-2 py-0.5 text-blue-700"
                            >
                              Confirmar
                            </button>
                            <button
                              data-testid={`slides-cancel-restore-${item.id}-${version.id}`}
                              onClick={() => setConfirmRestoreKey("")}
                              className="rounded border border-neutral-300 px-2 py-0.5"
                            >
                              Cancelar
                            </button>
                          </div>
                        ) : (
                          <button
                            data-testid={`slides-restore-${item.id}-${version.id}`}
                            onClick={() => setConfirmRestoreKey(`${item.id}:${version.id}`)}
                            className="rounded border border-neutral-300 px-2 py-0.5"
                          >
                            Restaurar
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </div>
      {html ? <IframeViewer html={html} title="Slides preview" /> : null}
    </section>
  );
}

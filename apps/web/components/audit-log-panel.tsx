"use client";

import { useEffect, useMemo, useState } from "react";
import { listAuditLogsFiltered } from "@/lib/api";

type AuditLog = {
  id: string;
  action: string;
  targetType: string;
  targetId: string;
  details: string;
  createdAt: string;
};

export function AuditLogPanel() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [error, setError] = useState("");
  const [actionFilter, setActionFilter] = useState("");
  const [targetTypeFilter, setTargetTypeFilter] = useState("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [savedFilters, setSavedFilters] = useState<Array<{ action: string; targetType: string }>>(
    []
  );

  const filtersKey = useMemo(() => "arca_audit_saved_filters", []);

  const refresh = async () => {
    setError("");
    try {
      const response = await listAuditLogsFiltered({
        action: actionFilter || undefined,
        targetType: targetTypeFilter || undefined,
        page,
        pageSize: 10
      });
      setLogs(response.items);
      setTotalPages(response.totalPages);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar audit log.");
    }
  };

  useEffect(() => {
    void refresh();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [actionFilter, targetTypeFilter, page]);

  useEffect(() => {
    try {
      const raw = window.localStorage.getItem(filtersKey);
      if (raw) {
        const parsed = JSON.parse(raw) as Array<{ action: string; targetType: string }>;
        setSavedFilters(parsed);
      }
    } catch {
      // ignore invalid local data
    }
  }, [filtersKey]);

  const saveCurrentFilter = () => {
    const next = [
      { action: actionFilter, targetType: targetTypeFilter },
      ...savedFilters.filter(
        (item) => !(item.action === actionFilter && item.targetType === targetTypeFilter)
      )
    ].slice(0, 5);
    setSavedFilters(next);
    window.localStorage.setItem(filtersKey, JSON.stringify(next));
  };

  return (
    <div className="rounded-xl border border-neutral-200 bg-white p-4">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-sm font-semibold">Audit Trail</h2>
        <button onClick={refresh} className="rounded border border-neutral-300 px-2 py-1 text-xs">
          Atualizar
        </button>
      </div>
      <div className="mb-3 grid gap-2 md:grid-cols-2">
        <input
          className="rounded border border-neutral-300 px-2 py-1 text-xs"
          placeholder="Filtro action"
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
        />
        <input
          className="rounded border border-neutral-300 px-2 py-1 text-xs"
          placeholder="Filtro target type"
          value={targetTypeFilter}
          onChange={(e) => setTargetTypeFilter(e.target.value)}
        />
      </div>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <button
          onClick={saveCurrentFilter}
          className="rounded border border-neutral-300 px-2 py-1 text-xs"
        >
          Salvar filtro atual
        </button>
        {savedFilters.map((filter, idx) => (
          <button
            key={`${filter.action}-${filter.targetType}-${idx}`}
            onClick={() => {
              setActionFilter(filter.action);
              setTargetTypeFilter(filter.targetType);
              setPage(1);
            }}
            className="rounded border border-neutral-300 px-2 py-1 text-[10px]"
          >
            {filter.action || "*"} / {filter.targetType || "*"}
          </button>
        ))}
      </div>
      {error ? <p className="mb-2 text-xs text-red-600">{error}</p> : null}
      {logs.length === 0 ? (
        <p className="text-xs text-neutral-500">Sem registros carregados.</p>
      ) : (
        <ul className="space-y-1">
          {logs.map((entry) => (
            <li key={entry.id} className="rounded border border-neutral-200 px-2 py-1 text-xs">
              <span className="font-medium">{entry.action}</span> • {entry.targetType} •{" "}
              {new Date(entry.createdAt).toLocaleString()}
            </li>
          ))}
        </ul>
      )}
      <div className="mt-3 flex items-center justify-between">
        <button
          className="rounded border border-neutral-300 px-2 py-1 text-xs disabled:opacity-50"
          disabled={page <= 1}
          onClick={() => setPage((prev) => Math.max(prev - 1, 1))}
        >
          Anterior
        </button>
        <span className="text-xs text-neutral-600">
          Página {page} de {totalPages}
        </span>
        <button
          className="rounded border border-neutral-300 px-2 py-1 text-xs disabled:opacity-50"
          disabled={page >= totalPages}
          onClick={() => setPage((prev) => Math.min(prev + 1, totalPages))}
        >
          Próxima
        </button>
      </div>
    </div>
  );
}

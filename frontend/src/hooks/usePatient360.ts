import { useCallback, useEffect } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/services/api";
import { AuditLog, DischargeSummary } from "@/types";

export function usePatient360(mrn: string | undefined, selectedEncounterId: number | null) {
  const queryClient = useQueryClient();

  const workspaceQuery = useQuery({
    queryKey: ["patient360", mrn, selectedEncounterId ?? "latest"],
    enabled: Boolean(mrn),
    queryFn: async () => {
      const effectiveEncId = selectedEncounterId ?? undefined;
      const [overview, categories, tmplRes, demoAccounts] = await Promise.all([
        api.getPatient360Overview(mrn!, effectiveEncId),
        api.getPatient360Categories(mrn!, effectiveEncId),
        api.getNoteTemplates().catch(() => ({ templates: [], categories_360: [] })),
        api.getDemoAccounts().catch(() => []),
      ]);
      return {
        overview,
        categories,
        noteTemplates: tmplRes.templates || [],
        demoAccounts,
      };
    },
  });

  const resolvedEncounterId =
    selectedEncounterId ??
    workspaceQuery.data?.overview.current_encounter?.id ??
    workspaceQuery.data?.overview.encounters[0]?.id ??
    null;

  const summaryIdFromOverview =
    workspaceQuery.data?.overview.current_encounter?.discharge_summary_id ?? null;

  const supportingQuery = useQuery({
    queryKey: ["encounterSupporting", resolvedEncounterId, summaryIdFromOverview],
    enabled: Boolean(resolvedEncounterId),
    queryFn: async () => {
      const encId = resolvedEncounterId!;
      const [documents, medications, timeline, notes, logs] = await Promise.all([
        api.getEncounterDocuments(encId).catch(() => []),
        api.getEncounterMedications(encId).catch(() => []),
        api.getEncounterTimeline(encId).catch(() => []),
        api.getEncounterNotes(encId).catch(() => []),
        api.getAuditLogs(1, 25).catch(() => ({ items: [] as AuditLog[] })),
      ]);

      let summary: DischargeSummary | null = null;
      if (summaryIdFromOverview) {
        summary = await api.getSummary(summaryIdFromOverview).catch(() => null);
      } else {
        const enc = await api.getEncounter(encId).catch(() => null);
        const encSumId = enc?.discharge_summary_id;
        summary = encSumId ? await api.getSummary(encSumId).catch(() => null) : null;
      }

      return {
        documents,
        medications,
        timeline,
        notes,
        auditLogs: logs.items || [],
        summary,
      };
    },
  });

  const refreshWorkspace = useCallback(async () => {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["patient360", mrn] }),
      queryClient.invalidateQueries({ queryKey: ["encounterSupporting"] }),
    ]);
  }, [queryClient, mrn]);

  useEffect(() => {
    const onAuthChanged = () => {
      void refreshWorkspace();
    };
    window.addEventListener("cardio-auth-changed", onAuthChanged);
    return () => window.removeEventListener("cardio-auth-changed", onAuthChanged);
  }, [refreshWorkspace]);

  return {
    overview: workspaceQuery.data?.overview ?? null,
    categories: workspaceQuery.data?.categories ?? [],
    noteTemplates: workspaceQuery.data?.noteTemplates ?? [],
    demoAccounts: workspaceQuery.data?.demoAccounts ?? [],
    resolvedEncounterId,
    documents: supportingQuery.data?.documents ?? [],
    medications: supportingQuery.data?.medications ?? [],
    timeline: supportingQuery.data?.timeline ?? [],
    notes: supportingQuery.data?.notes ?? [],
    auditLogs: supportingQuery.data?.auditLogs ?? [],
    summary: supportingQuery.data?.summary ?? null,
    loading: workspaceQuery.isLoading,
    error: workspaceQuery.error instanceof Error ? workspaceQuery.error.message : null,
    refreshWorkspace,
  };
}

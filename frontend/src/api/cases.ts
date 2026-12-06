import { request } from "./client";
import type { CaseCreate, CaseDetail, CaseSummary } from "./types";

export function createCase(payload: CaseCreate): Promise<CaseDetail> {
  return request<CaseDetail>("/api/cases", { method: "POST", body: payload });
}

export function listCases(): Promise<CaseSummary[]> {
  return request<CaseSummary[]>("/api/cases");
}

export function getCase(id: string): Promise<CaseDetail> {
  return request<CaseDetail>(`/api/cases/${encodeURIComponent(id)}`);
}

export function fetchWorkQueue(): Promise<CaseSummary[]> {
  return request<CaseSummary[]>("/api/work-queue");
}

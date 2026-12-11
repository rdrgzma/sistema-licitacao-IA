import { api } from "./client"
import type {
  DashboardStats,
  DecisionStage,
  EditalDetail,
  EditalListItem,
  Paginated,
} from "@/lib/types"

export interface EditalFilters {
  status?: string
  decision_stage?: string
  decisao?: string
  prazo?: string
  uf?: string
  q?: string
  page?: number
}

export async function listEditais(filters: EditalFilters = {}) {
  const params = Object.fromEntries(
    Object.entries(filters).filter(([, v]) => v !== undefined && v !== "")
  )
  const { data } = await api.get<Paginated<EditalListItem>>("/editais/", { params })
  return data
}

export async function getEdital(id: number) {
  const { data } = await api.get<EditalDetail>(`/editais/${id}/`)
  return data
}

export async function getStats() {
  const { data } = await api.get<DashboardStats>("/editais/stats/")
  return data
}

export async function decidirEdital(id: number, stage: DecisionStage) {
  const { data } = await api.patch<EditalListItem>(`/editais/${id}/decidir/`, {
    decision_stage: stage,
  })
  return data
}

export async function analisarEdital(id: number, forcar = false) {
  const { data } = await api.post(`/agente/editais/${id}/analisar/`, { forcar })
  return data
}

export async function enviarFeedback(
  id: number,
  payload: { correto: boolean; decisao_correta?: string; comentario?: string }
) {
  const { data } = await api.post(`/agente/editais/${id}/feedback/`, payload)
  return data
}

export async function analisarPendentes(limite = 50) {
  const { data } = await api.post("/agente/analisar-pendentes/", { limite })
  return data
}

export async function ingerirEditais(data_inicial: string, data_final: string) {
  const { data } = await api.post("/editais/ingerir/", { data_inicial, data_final })
  return data
}

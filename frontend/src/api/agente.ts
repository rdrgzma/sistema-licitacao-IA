import { api } from "./client"
import type { AgentConfig, Capability, Paginated } from "@/lib/types"

export async function getAgentConfig() {
  const { data } = await api.get<AgentConfig>("/agente/config/")
  return data
}

export async function updateAgentConfig(
  payload: Partial<AgentConfig> & { openai_api_key?: string }
) {
  const { data } = await api.put<AgentConfig>("/agente/config/", payload)
  return data
}

export async function listCapabilities() {
  const { data } = await api.get<Paginated<Capability>>("/agente/capacidades/")
  return data.results
}

export async function createCapability(payload: Partial<Capability>) {
  const { data } = await api.post<Capability>("/agente/capacidades/", payload)
  return data
}

export async function updateCapability(id: number, payload: Partial<Capability>) {
  const { data } = await api.patch<Capability>(`/agente/capacidades/${id}/`, payload)
  return data
}

export async function deleteCapability(id: number) {
  await api.delete(`/agente/capacidades/${id}/`)
}

export async function reindexCapabilities() {
  const { data } = await api.post<{ indexadas: number }>("/agente/capacidades/reindexar/", {})
  return data
}

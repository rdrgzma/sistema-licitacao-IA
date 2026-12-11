import { api } from "./client"
import type { Role } from "@/context/AuthContext"

export interface ManagedUser {
  id: number
  email: string
  full_name: string
  role: Role
  is_active: boolean
  date_joined?: string
}

export const ROLE_OPTS: { value: Role; label: string }[] = [
  { value: "admin", label: "Administrador" },
  { value: "diretoria", label: "Diretoria" },
  { value: "licitacao", label: "Licitação" },
]

export async function listUsers() {
  const { data } = await api.get<{ results: ManagedUser[]; count: number }>("/users/")
  return data
}

export async function createUser(payload: {
  email: string; full_name: string; role: Role; password: string; is_active?: boolean
}) {
  const { data } = await api.post<ManagedUser>("/users/", payload)
  return data
}

export async function updateUser(id: number, payload: Partial<ManagedUser> & { password?: string }) {
  const { data } = await api.patch<ManagedUser>(`/users/${id}/`, payload)
  return data
}

export async function deleteUser(id: number) {
  await api.delete(`/users/${id}/`)
}

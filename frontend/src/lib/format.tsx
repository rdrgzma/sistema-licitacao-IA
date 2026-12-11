import type { AnalysisStatus, Decisao, DecisionStage } from "./types"
import type { BadgeProps } from "@/components/ui/badge"

export function brl(value: string | number | null): string {
  if (value == null || value === "") return "—"
  const n = typeof value === "string" ? parseFloat(value) : value
  return n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" })
}

export function dataBR(value: string | null): string {
  if (!value) return "—"
  return new Date(value).toLocaleDateString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  })
}

/** Dias até a data (negativo = já passou). Null se sem data. */
export function diasAte(value: string | null): number | null {
  if (!value) return null
  const alvo = new Date(value)
  const hoje = new Date()
  hoje.setHours(0, 0, 0, 0)
  const d = new Date(alvo)
  d.setHours(0, 0, 0, 0)
  return Math.round((d.getTime() - hoje.getTime()) / 86400000)
}

/** Rótulo + cor para o prazo de encerramento das propostas. */
export function prazoInfo(value: string | null): { label: string; className: string } {
  const dias = diasAte(value)
  if (dias === null) return { label: "—", className: "text-muted-foreground" }
  if (dias < 0) return { label: "Encerrado", className: "text-muted-foreground line-through" }
  if (dias === 0) return { label: "Hoje", className: "text-rose-600 font-semibold dark:text-rose-400" }
  if (dias <= 3) return { label: `${dias}d restantes`, className: "text-rose-600 font-semibold dark:text-rose-400" }
  if (dias <= 7) return { label: `${dias}d restantes`, className: "text-amber-600 font-medium dark:text-amber-400" }
  return { label: `${dias}d restantes`, className: "text-muted-foreground" }
}

export const STATUS_LABEL: Record<AnalysisStatus, string> = {
  pendente: "Pendente",
  na_fila: "Na fila",
  analisando: "Analisando",
  analisado: "Analisado",
  erro: "Erro",
}

export const STATUS_VARIANT: Record<AnalysisStatus, BadgeProps["variant"]> = {
  pendente: "secondary",
  na_fila: "secondary",
  analisando: "warning",
  analisado: "default",
  erro: "destructive",
}

export const DECISAO_LABEL: Record<Decisao, string> = {
  pode_participar: "Pode participar",
  nao_pode: "Não pode",
  inconclusivo: "Inconclusivo",
}

export const DECISAO_VARIANT: Record<Decisao, BadgeProps["variant"]> = {
  pode_participar: "success",
  nao_pode: "destructive",
  inconclusivo: "warning",
}

export const STAGE_LABEL: Record<DecisionStage, string> = {
  pendente: "Pendente",
  vamos_participar: "Vamos participar",
  nao_vamos: "Não vamos",
  ganhamos: "Ganhamos",
}

export function precisaoColor(p: number): string {
  if (p >= 85) return "text-emerald-600 dark:text-emerald-400"
  if (p >= 65) return "text-amber-600 dark:text-amber-400"
  return "text-rose-600 dark:text-rose-400"
}

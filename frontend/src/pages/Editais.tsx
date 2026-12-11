import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import { Search, Loader2 } from "lucide-react"
import { listEditais, type EditalFilters } from "@/api/editais"
import type { EditalListItem, Paginated } from "@/lib/types"
import {
  DECISAO_LABEL, DECISAO_VARIANT, STATUS_LABEL, STATUS_VARIANT, brl, dataBR, prazoInfo,
} from "@/lib/format"
import { Badge } from "@/components/ui/badge"
import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select"
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table"

const STATUS_OPTS = ["pendente", "na_fila", "analisando", "analisado", "erro"]

export default function Editais() {
  const navigate = useNavigate()
  const [data, setData] = useState<Paginated<EditalListItem> | null>(null)
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState("")
  const [status, setStatus] = useState("todos")
  const [decisao, setDecisao] = useState("todas")
  const [stage, setStage] = useState("todas")
  const [prazo, setPrazo] = useState("vigentes")
  const [uf, setUf] = useState("")
  const [page, setPage] = useState(1)

  async function load(filters: EditalFilters, silent = false) {
    if (!silent) setLoading(true)
    try {
      setData(await listEditais(filters))
    } finally {
      if (!silent) setLoading(false)
    }
  }

  const filtros = {
    q,
    status: status === "todos" ? "" : status,
    decisao: decisao === "todas" ? "" : decisao,
    decision_stage: stage === "todas" ? "" : stage,
    prazo: stage === "ganhamos" || stage === "vamos_participar" ? "todos" : prazo,
    uf,
    page,
  }

  useEffect(() => {
    const t = setTimeout(() => load(filtros), 300)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, status, decisao, stage, prazo, uf, page])

  // Atualização ao vivo (cron processando a fila) — refresh silencioso a cada 8s.
  useEffect(() => {
    const id = setInterval(() => load(filtros, true), 8000)
    return () => clearInterval(id)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q, status, decisao, stage, prazo, uf, page])

  const totalPages = data ? Math.ceil(data.count / 20) : 1

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Editais</h1>
          <p className="text-sm text-muted-foreground">
            {data ? `${data.count} editais` : "Carregando…"} — fonte PNCP
          </p>
        </div>
        <span className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium text-muted-foreground">
          <span className="relative flex size-2">
            <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-500 opacity-75" />
            <span className="relative inline-flex size-2 rounded-full bg-emerald-500" />
          </span>
          Análise automática ativa
        </span>
      </div>

      <Card className="p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              placeholder="Buscar no objeto do edital…"
              className="pl-9"
              value={q}
              onChange={(e) => { setPage(1); setQ(e.target.value) }}
            />
          </div>
          <Select value={decisao} onValueChange={(v) => { setPage(1); setDecisao(v) }}>
            <SelectTrigger className="sm:w-52"><SelectValue placeholder="Decisão da IA" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="todas">Todas as decisões</SelectItem>
              <SelectItem value="pode_participar">✅ Posso participar</SelectItem>
              <SelectItem value="nao_pode">⛔ Não posso</SelectItem>
              <SelectItem value="inconclusivo">⚠️ Inconclusivo</SelectItem>
            </SelectContent>
          </Select>
          <Select value={stage} onValueChange={(v) => { setPage(1); setStage(v) }}>
            <SelectTrigger className="sm:w-44"><SelectValue placeholder="Situação" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="todas">Toda situação</SelectItem>
              <SelectItem value="pendente">Pendente</SelectItem>
              <SelectItem value="vamos_participar">Vamos participar</SelectItem>
              <SelectItem value="ganhamos">🏆 Ganhamos</SelectItem>
              <SelectItem value="nao_vamos">Não vamos</SelectItem>
            </SelectContent>
          </Select>
          <Select value={prazo} onValueChange={(v) => { setPage(1); setPrazo(v) }}>
            <SelectTrigger className="sm:w-40"><SelectValue placeholder="Prazo" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="vigentes">Prazo vigente</SelectItem>
              <SelectItem value="vencidos">Vencidos</SelectItem>
              <SelectItem value="todos">Todos os prazos</SelectItem>
            </SelectContent>
          </Select>
          <Select value={status} onValueChange={(v) => { setPage(1); setStatus(v) }}>
            <SelectTrigger className="sm:w-40"><SelectValue placeholder="Status" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="todos">Todos os status</SelectItem>
              {STATUS_OPTS.map((s) => (
                <SelectItem key={s} value={s}>{STATUS_LABEL[s as keyof typeof STATUS_LABEL]}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Input
            placeholder="UF"
            className="sm:w-24 uppercase"
            maxLength={2}
            value={uf}
            onChange={(e) => { setPage(1); setUf(e.target.value.toUpperCase()) }}
          />
        </div>
      </Card>

      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-[34%]">Objeto</TableHead>
              <TableHead>Município/UF</TableHead>
              <TableHead>Valor estimado</TableHead>
              <TableHead>Prazo p/ propostas</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Decisão IA</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {loading &&
              Array.from({ length: 8 }).map((_, i) => (
                <TableRow key={i}>
                  <TableCell colSpan={6}><Skeleton className="h-5 w-full" /></TableCell>
                </TableRow>
              ))}
            {!loading && data?.results.length === 0 && (
              <TableRow>
                <TableCell colSpan={6} className="text-center text-muted-foreground py-10">
                  Nenhum edital encontrado.
                </TableCell>
              </TableRow>
            )}
            {!loading &&
              data?.results.map((e) => (
                <TableRow
                  key={e.id}
                  className="cursor-pointer"
                  onClick={() => navigate(`/editais/${e.id}`)}
                >
                  <TableCell className="font-medium">
                    <span className="line-clamp-2">{e.objeto}</span>
                    <span className="text-xs text-muted-foreground">{e.modalidade_nome}</span>
                  </TableCell>
                  <TableCell className="whitespace-nowrap">{e.municipio}/{e.uf}</TableCell>
                  <TableCell className="whitespace-nowrap">{brl(e.valor_estimado)}</TableCell>
                  <TableCell className="whitespace-nowrap">
                    {e.data_encerramento_proposta ? (
                      <div className="leading-tight">
                        <div>{dataBR(e.data_encerramento_proposta)}</div>
                        <div className={`text-xs ${prazoInfo(e.data_encerramento_proposta).className}`}>
                          {prazoInfo(e.data_encerramento_proposta).label}
                        </div>
                      </div>
                    ) : (
                      <span className="text-xs text-muted-foreground">—</span>
                    )}
                  </TableCell>
                  <TableCell>
                    <Badge variant={STATUS_VARIANT[e.status]}>{STATUS_LABEL[e.status]}</Badge>
                  </TableCell>
                  <TableCell>
                    {e.decisao ? (
                      <div className="flex items-center gap-2">
                        <Badge variant={DECISAO_VARIANT[e.decisao]}>{DECISAO_LABEL[e.decisao]}</Badge>
                        {e.precisao != null && (
                          <span className="text-xs font-medium text-muted-foreground">{e.precisao}%</span>
                        )}
                      </div>
                    ) : (
                      <span className="text-xs text-muted-foreground">—</span>
                    )}
                  </TableCell>
                </TableRow>
              ))}
          </TableBody>
        </Table>
      </Card>

      <div className="flex items-center justify-between text-sm">
        <span className="text-muted-foreground">
          Página {page} de {totalPages || 1}
        </span>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" disabled={page <= 1 || loading}
            onClick={() => setPage((p) => p - 1)}>Anterior</Button>
          <Button variant="outline" size="sm" disabled={page >= totalPages || loading}
            onClick={() => setPage((p) => p + 1)}>
            {loading ? <Loader2 className="size-4 animate-spin" /> : "Próxima"}
          </Button>
        </div>
      </div>
    </div>
  )
}

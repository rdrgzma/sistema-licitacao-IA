import { useEffect, useState } from "react"
import { useNavigate, useParams } from "react-router-dom"
import {
  ArrowLeft, FileText, ExternalLink, Download, Sparkles, Loader2, CheckCircle2, XCircle, Trophy, ThumbsUp, ThumbsDown,
} from "lucide-react"
import { analisarEdital, decidirEdital, enviarFeedback, getEdital } from "@/api/editais"
import type { EditalDetail as TEditalDetail, DecisionStage } from "@/lib/types"
import {
  DECISAO_LABEL, DECISAO_VARIANT, STAGE_LABEL, STATUS_LABEL, STATUS_VARIANT,
  brl, dataBR, precisaoColor,
} from "@/lib/format"
import { useAuth } from "@/context/AuthContext"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { Textarea } from "@/components/ui/textarea"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select"

export default function EditalDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const [edital, setEdital] = useState<TEditalDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [acting, setActing] = useState(false)
  const [erro, setErro] = useState("")
  const [decideMsg, setDecideMsg] = useState("")

  const isDiretoria = user?.role === "diretoria" || user?.role === "admin"

  async function load(silent = false) {
    if (!id) return
    if (!silent) setLoading(true)
    setErro("")
    try {
      setEdital(await getEdital(Number(id)))
    } catch (e: any) {
      const status = e?.response?.status
      setErro(status === 404 ? "Edital não encontrado." : "Não foi possível carregar o edital. Tente novamente.")
    } finally {
      setLoading(false)
    }
  }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { load() }, [id])

  async function onAnalisar() {
    if (!edital) return
    setActing(true)
    try {
      await analisarEdital(edital.id, true)
      await load(true)
    } finally { setActing(false) }
  }

  async function onDecidir(stage: DecisionStage) {
    if (!edital) return
    setActing(true)
    try {
      const atualizado = await decidirEdital(edital.id, stage)
      setEdital((prev) => (prev ? { ...prev, decision_stage: atualizado.decision_stage } : prev))
      setDecideMsg(STAGE_LABEL[stage])
      setTimeout(() => setDecideMsg(""), 2500)
    } catch {
      setDecideMsg("Erro ao salvar a decisão.")
    } finally { setActing(false) }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-40" />
        <Skeleton className="h-6 w-2/3" />
        <div className="grid gap-6 lg:grid-cols-3">
          <Skeleton className="h-80 lg:col-span-2" />
          <Skeleton className="h-80" />
        </div>
      </div>
    )
  }
  if (erro || !edital) {
    return (
      <div className="space-y-4">
        <Button variant="ghost" size="sm" onClick={() => navigate("/editais")} className="-ml-2">
          <ArrowLeft className="size-4" /> Voltar para Editais
        </Button>
        <Card>
          <CardContent className="py-12 text-center space-y-2">
            <p className="text-lg font-semibold">{erro || "Edital não encontrado."}</p>
            <p className="text-sm text-muted-foreground">
              Verifique o link ou volte para a lista de editais.
            </p>
            <Button variant="outline" onClick={() => load()} className="mt-2">Tentar novamente</Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  const a = edital.analise

  return (
    <div className="space-y-6">
      <Button variant="ghost" size="sm" onClick={() => navigate(-1)} className="-ml-2">
        <ArrowLeft className="size-4" /> Voltar
      </Button>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Badge variant={STATUS_VARIANT[edital.status]}>{STATUS_LABEL[edital.status]}</Badge>
            <Badge variant="outline">{edital.modalidade_nome}</Badge>
            <Badge variant="outline">Pipeline: {STAGE_LABEL[edital.decision_stage]}</Badge>
          </div>
          <h1 className="text-xl font-semibold tracking-tight max-w-3xl">{edital.objeto}</h1>
          <p className="text-sm text-muted-foreground">
            {edital.orgao_razao_social} — {edital.municipio}/{edital.uf} · {edital.numero_controle_pncp}
          </p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Análise da IA */}
        <div className="lg:col-span-2 space-y-6">
          <Card>
            <CardHeader className="flex-row items-center justify-between space-y-0">
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="size-5 text-primary" /> Análise da IA
              </CardTitle>
              <Button size="sm" variant="outline" onClick={onAnalisar} disabled={acting}>
                {acting ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />}
                {a ? "Reanalisar" : "Analisar"}
              </Button>
            </CardHeader>
            <CardContent className="space-y-5">
              {!a && (
                <p className="text-sm text-muted-foreground">
                  Este edital ainda não foi analisado. Clique em “Analisar”.
                </p>
              )}
              {a && (
                <>
                  <div className="flex items-center gap-4">
                    <Badge variant={DECISAO_VARIANT[a.decisao]} className="text-sm px-3 py-1">
                      {DECISAO_LABEL[a.decisao]}
                    </Badge>
                    <div className="flex items-baseline gap-1.5">
                      <span className={`text-3xl font-bold ${precisaoColor(a.precisao)}`}>{a.precisao}</span>
                      <span className="text-sm text-muted-foreground">/100 de precisão</span>
                    </div>
                    {a.modo === "heuristico" && (
                      <Badge variant="warning">modo heurístico</Badge>
                    )}
                  </div>
                  <div className="h-2 w-full rounded-full bg-muted overflow-hidden">
                    <div className="h-full bg-primary transition-all" style={{ width: `${a.precisao}%` }} />
                  </div>

                  <div>
                    <h3 className="text-sm font-semibold mb-1">Resumo executivo</h3>
                    <p className="text-sm text-muted-foreground">{a.resumo_executivo}</p>
                  </div>

                  {a.pontos_relevantes.length > 0 && (
                    <div>
                      <h3 className="text-sm font-semibold mb-1">Pontos relevantes</h3>
                      <ul className="text-sm text-muted-foreground list-disc pl-5 space-y-0.5">
                        {a.pontos_relevantes.map((p, i) => <li key={i}>{p}</li>)}
                      </ul>
                    </div>
                  )}

                  {a.servicos_identificados.length > 0 && (
                    <div>
                      <h3 className="text-sm font-semibold mb-1">Serviços identificados</h3>
                      <div className="flex flex-wrap gap-1.5">
                        {a.servicos_identificados.map((s, i) => (
                          <Badge key={i} variant="secondary">{s}</Badge>
                        ))}
                      </div>
                    </div>
                  )}

                  <div>
                    <h3 className="text-sm font-semibold mb-1">Justificativa</h3>
                    <p className="text-sm text-muted-foreground">{a.justificativa}</p>
                  </div>

                  {isDiretoria && <FeedbackBlock edital={edital} onSaved={load} />}
                </>
              )}
            </CardContent>
          </Card>

          {/* Documentos */}
          <Card>
            <CardHeader>
              <CardTitle>Documentos do edital ({edital.arquivos.length})</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {edital.arquivos.length === 0 && (
                <p className="text-sm text-muted-foreground">
                  Documentos ainda não baixados para este edital.
                </p>
              )}
              {edital.arquivos.map((arq) => {
                const href = arq.arquivo || arq.url_origem // PDF guardado; fallback p/ origem
                const local = !!arq.arquivo
                return (
                  <div
                    key={arq.id}
                    className="flex items-center gap-3 rounded-md border p-2.5 text-sm hover:bg-accent"
                  >
                    <FileText className="size-5 text-primary shrink-0" />
                    <div className="flex-1 min-w-0">
                      <div className="truncate font-medium">{arq.titulo || arq.tipo_documento || "Documento"}</div>
                      <div className="text-xs text-muted-foreground">
                        {arq.tipo_documento}{local ? " · PDF disponível" : " · no portal de origem"}
                      </div>
                    </div>
                    <a href={href} target="_blank" rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-md border px-2 py-1 text-xs font-medium hover:bg-background">
                      {local ? <Download className="size-3.5" /> : <ExternalLink className="size-3.5" />}
                      {local ? "Abrir PDF" : "Abrir"}
                    </a>
                  </div>
                )
              })}
            </CardContent>
          </Card>
        </div>

        {/* Coluna lateral: dados + decisão */}
        <div className="space-y-6">
          <Card>
            <CardHeader><CardTitle>Dados do edital</CardTitle></CardHeader>
            <CardContent className="space-y-3 text-sm">
              <Info label="Valor estimado" value={brl(edital.valor_estimado)} />
              <Info label="Publicação" value={dataBR(edital.data_publicacao)} />
              <Info label="Encerramento" value={dataBR(edital.data_encerramento_proposta)} />
              <Info label="Situação" value={edital.situacao || "—"} />
              <Info label="Órgão (CNPJ)" value={edital.orgao_cnpj} />
              {edital.link_origem && (
                <a href={edital.link_origem} target="_blank" rel="noreferrer"
                  className="inline-flex items-center gap-1 text-primary text-sm hover:underline">
                  Portal de origem <ExternalLink className="size-3.5" />
                </a>
              )}
            </CardContent>
          </Card>

          {isDiretoria && (
            <Card>
              <CardHeader><CardTitle>Decisão da diretoria</CardTitle></CardHeader>
              <CardContent className="space-y-2">
                <p className="text-sm text-muted-foreground mb-2">
                  Estágio atual:{" "}
                  <Badge variant={
                    edital.decision_stage === "vamos_participar" ? "success"
                      : edital.decision_stage === "nao_vamos" ? "destructive" : "secondary"
                  }>{STAGE_LABEL[edital.decision_stage]}</Badge>
                </p>
                <Button
                  className="w-full justify-start"
                  variant={edital.decision_stage === "vamos_participar" ? "default" : "outline"}
                  disabled={acting}
                  onClick={() => onDecidir("vamos_participar")}>
                  <CheckCircle2 className="size-4" /> Vamos participar
                </Button>
                <Button
                  className="w-full justify-start"
                  disabled={acting}
                  style={edital.decision_stage === "ganhamos"
                    ? { background: "#2563eb", color: "white" } : undefined}
                  variant={edital.decision_stage === "ganhamos" ? "default" : "outline"}
                  onClick={() => onDecidir("ganhamos")}>
                  <Trophy className={`size-4 ${edital.decision_stage === "ganhamos" ? "text-white" : "text-blue-600"}`} /> Ganhamos
                </Button>
                <Button
                  className="w-full justify-start"
                  variant={edital.decision_stage === "nao_vamos" ? "destructive" : "outline"}
                  disabled={acting}
                  onClick={() => onDecidir("nao_vamos")}>
                  <XCircle className="size-4" /> Não vamos
                </Button>
                <Button className="w-full justify-start" variant="ghost" disabled={acting}
                  onClick={() => onDecidir("pendente")}>
                  Voltar para pendente
                </Button>
                {decideMsg && (
                  <p className="flex items-center gap-1 text-sm text-emerald-600 pt-1">
                    <CheckCircle2 className="size-4" /> {decideMsg}
                  </p>
                )}
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-2">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium text-right">{value}</span>
    </div>
  )
}

function FeedbackBlock({ edital, onSaved }: { edital: TEditalDetail; onSaved: () => void }) {
  const a = edital.analise!
  const [mode, setMode] = useState<null | "wrong">(null)
  const [decisao, setDecisao] = useState("")
  const [comentario, setComentario] = useState("")
  const [busy, setBusy] = useState(false)

  async function send(correto: boolean, decisao_correta?: string) {
    setBusy(true)
    try {
      await enviarFeedback(edital.id, { correto, decisao_correta, comentario })
      setMode(null); setComentario(""); setDecisao("")
      onSaved()
    } finally { setBusy(false) }
  }

  const avaliado = a.feedback_correto !== null

  return (
    <div className="rounded-md border bg-muted/30 p-3 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold">Validação da diretoria</h3>
        {avaliado && (
          <span className="text-xs text-muted-foreground">
            por {a.feedback_por_nome}
          </span>
        )}
      </div>

      {avaliado ? (
        <div className="space-y-1 text-sm">
          {a.feedback_correto ? (
            <Badge variant="success">IA acertou ✓</Badge>
          ) : (
            <div className="flex items-center gap-2">
              <Badge variant="destructive">IA errou</Badge>
              {a.feedback_decisao_correta && (
                <span className="text-muted-foreground">
                  correto: {DECISAO_LABEL[a.feedback_decisao_correta as keyof typeof DECISAO_LABEL]}
                </span>
              )}
            </div>
          )}
          {a.feedback_comentario && (
            <p className="text-muted-foreground italic">“{a.feedback_comentario}”</p>
          )}
          <Button variant="link" size="sm" className="h-auto p-0" onClick={() => setMode("wrong")}>
            Reavaliar
          </Button>
        </div>
      ) : mode === "wrong" ? (
        <div className="space-y-2">
          <Select value={decisao} onValueChange={setDecisao}>
            <SelectTrigger><SelectValue placeholder="Qual seria a decisão correta?" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="pode_participar">Pode participar</SelectItem>
              <SelectItem value="nao_pode">Não pode</SelectItem>
              <SelectItem value="inconclusivo">Inconclusivo</SelectItem>
            </SelectContent>
          </Select>
          <Textarea rows={2} placeholder="Comentário (opcional)" value={comentario}
            onChange={(e) => setComentario(e.target.value)} />
          <div className="flex gap-2">
            <Button size="sm" disabled={busy || !decisao} onClick={() => send(false, decisao)}>
              Registrar correção
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setMode(null)}>Cancelar</Button>
          </div>
        </div>
      ) : (
        <div className="space-y-2">
          <p className="text-sm text-muted-foreground">A análise da IA está correta?</p>
          <div className="flex gap-2">
            <Button size="sm" variant="outline" disabled={busy} onClick={() => send(true)}>
              <ThumbsUp className="size-4 text-emerald-600" /> Sim, acertou
            </Button>
            <Button size="sm" variant="outline" disabled={busy} onClick={() => setMode("wrong")}>
              <ThumbsDown className="size-4 text-rose-600" /> Não
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}

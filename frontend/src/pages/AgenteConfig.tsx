import { useEffect, useState } from "react"
import {
  Bot, Save, Loader2, Plus, Trash2, RefreshCw, Database, CheckCircle2, KeyRound, Sparkles,
} from "lucide-react"
import {
  createCapability, deleteCapability, getAgentConfig, listCapabilities,
  reindexCapabilities, updateAgentConfig, updateCapability,
} from "@/api/agente"
import type { AgentConfig, Capability } from "@/lib/types"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Switch } from "@/components/ui/switch"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"

export default function AgenteConfig() {
  const [cfg, setCfg] = useState<AgentConfig | null>(null)
  const [caps, setCaps] = useState<Capability[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [savedAt, setSavedAt] = useState(false)
  const [apiKey, setApiKey] = useState("")

  async function load() {
    const [c, k] = await Promise.all([getAgentConfig(), listCapabilities()])
    setCfg(c); setCaps(k); setLoading(false)
  }
  useEffect(() => { load() }, [])

  async function saveCfg() {
    if (!cfg) return
    setSaving(true)
    try {
      const payload: Partial<AgentConfig> & { openai_api_key?: string } = {
        nome: cfg.nome,
        nome_empresa: cfg.nome_empresa,
        instrucoes: cfg.instrucoes,
        criterios_decisao: cfg.criterios_decisao,
        termos_area: cfg.termos_area,
        termos_fora: cfg.termos_fora,
        limiar_precisao: cfg.limiar_precisao,
        modelo_triagem: cfg.modelo_triagem,
        modelo_decisao: cfg.modelo_decisao,
      }
      if (apiKey.trim()) payload.openai_api_key = apiKey.trim()
      const saved = await updateAgentConfig(payload)
      setCfg(saved)
      setApiKey("")
      setSavedAt(true)
      setTimeout(() => setSavedAt(false), 2500)
    } finally { setSaving(false) }
  }

  if (loading || !cfg) {
    return <div className="space-y-4"><Skeleton className="h-8 w-64" /><Skeleton className="h-96" /></div>
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center gap-3">
        <span className="flex size-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
          <Bot className="size-5" />
        </span>
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Configuração do Agente</h1>
          <p className="text-sm text-muted-foreground">
            Treinamento e critérios que guiam a análise dos editais.
          </p>
        </div>
      </div>

      {/* Integração OpenAI (configurações do sistema) */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <KeyRound className="size-5 text-primary" /> Integração OpenAI (ChatGPT)
          </CardTitle>
          <CardDescription>
            Chave de API e modelos usados na análise. Guardado no sistema (não no servidor de arquivos).
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium">Status:</span>
            {cfg.openai_configurado
              ? <Badge variant="success">Chave configurada — IA real ativa</Badge>
              : <Badge variant="warning">Sem chave — rodando em modo heurístico</Badge>}
          </div>
          <Field label="Chave de API da OpenAI">
            <Input type="password" autoComplete="off"
              placeholder={cfg.openai_configurado ? "•••••••••• (deixe em branco para manter)" : "sk-..."}
              value={apiKey} onChange={(e) => setApiKey(e.target.value)} />
            <p className="text-xs text-muted-foreground">
              A chave nunca é exibida de volta por segurança. Preencha apenas para definir ou trocar.
            </p>
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Modelo de triagem (rápido/barato)">
              <Input placeholder="gpt-5-nano" value={cfg.modelo_triagem}
                onChange={(e) => setCfg({ ...cfg, modelo_triagem: e.target.value })} />
            </Field>
            <Field label="Modelo de decisão (preciso)">
              <Input placeholder="gpt-5" value={cfg.modelo_decisao}
                onChange={(e) => setCfg({ ...cfg, modelo_decisao: e.target.value })} />
            </Field>
          </div>
        </CardContent>
      </Card>

      {/* Comportamento do agente */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Sparkles className="size-5 text-primary" /> Comportamento do agente
          </CardTitle>
          <CardDescription>Persona, critérios de decisão e limiar de precisão.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Nome da empresa">
              <Input value={cfg.nome_empresa} placeholder="Sua Empresa"
                onChange={(e) => setCfg({ ...cfg, nome_empresa: e.target.value })} />
            </Field>
            <Field label="Nome do agente">
              <Input value={cfg.nome} onChange={(e) => setCfg({ ...cfg, nome: e.target.value })} />
            </Field>
            <Field label={`Limiar de precisão: ${cfg.limiar_precisao}%`}>
              <input
                type="range" min={0} max={100} value={cfg.limiar_precisao}
                onChange={(e) => setCfg({ ...cfg, limiar_precisao: Number(e.target.value) })}
                className="w-full accent-[var(--primary)]"
              />
            </Field>
          </div>
          <Field label="Instruções (persona / como analisar)">
            <Textarea rows={4} value={cfg.instrucoes}
              onChange={(e) => setCfg({ ...cfg, instrucoes: e.target.value })} />
          </Field>
          <Field label="Critérios de decisão (PODE / NÃO PODE)">
            <Textarea rows={4} value={cfg.criterios_decisao}
              onChange={(e) => setCfg({ ...cfg, criterios_decisao: e.target.value })} />
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Palavras-chave da área (uma por linha)">
              <Textarea rows={5} value={cfg.termos_area}
                placeholder={"limpeza predial\nmanutenção predial\nportaria"}
                onChange={(e) => setCfg({ ...cfg, termos_area: e.target.value })} />
              <p className="text-xs text-muted-foreground">
                Usadas na triagem e no modo sem IA. Em branco = usa os títulos das capacidades.
              </p>
            </Field>
            <Field label="Palavras-chave FORA da área (uma por linha)">
              <Textarea rows={5} value={cfg.termos_fora}
                placeholder={"medicamento\nmerenda\npavimentação"}
                onChange={(e) => setCfg({ ...cfg, termos_fora: e.target.value })} />
              <p className="text-xs text-muted-foreground">
                Indicam que o edital não é para a empresa (ex.: produtos que vocês não fornecem).
              </p>
            </Field>
          </div>
          <div className="flex items-center gap-3">
            <Button onClick={saveCfg} disabled={saving}>
              {saving ? <Loader2 className="size-4 animate-spin" /> : <Save className="size-4" />}
              Salvar configurações
            </Button>
            {savedAt && (
              <span className="flex items-center gap-1 text-sm text-emerald-600">
                <CheckCircle2 className="size-4" /> Salvo
              </span>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Capacidades / RAG */}
      <CapabilitiesManager caps={caps} onChange={setCaps} />
    </div>
  )
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="space-y-2">
      <Label>{label}</Label>
      {children}
    </div>
  )
}

function CapabilitiesManager({
  caps, onChange,
}: { caps: Capability[]; onChange: (c: Capability[]) => void }) {
  const [titulo, setTitulo] = useState("")
  const [descricao, setDescricao] = useState("")
  const [busy, setBusy] = useState(false)
  const [reindexed, setReindexed] = useState<number | null>(null)

  async function add() {
    if (!titulo.trim() || !descricao.trim()) return
    setBusy(true)
    try {
      const c = await createCapability({ titulo, descricao, ativo: true })
      onChange([...caps, c].sort((a, b) => a.titulo.localeCompare(b.titulo)))
      setTitulo(""); setDescricao("")
    } finally { setBusy(false) }
  }

  async function toggle(c: Capability) {
    const updated = await updateCapability(c.id, { ativo: !c.ativo })
    onChange(caps.map((x) => (x.id === c.id ? updated : x)))
  }

  async function remove(c: Capability) {
    await deleteCapability(c.id)
    onChange(caps.filter((x) => x.id !== c.id))
  }

  async function reindex() {
    setBusy(true)
    try {
      const r = await reindexCapabilities()
      setReindexed(r.indexadas)
      setTimeout(() => setReindexed(null), 3000)
    } finally { setBusy(false) }
  }

  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <div>
          <CardTitle className="flex items-center gap-2">
            <Database className="size-5 text-primary" /> Capacidades da empresa (RAG)
          </CardTitle>
          <CardDescription>
            Serviços/produtos que a sua empresa fornece — base de conhecimento usada na análise.
          </CardDescription>
        </div>
        <Button variant="outline" size="sm" onClick={reindex} disabled={busy}>
          <RefreshCw className={`size-4 ${busy ? "animate-spin" : ""}`} /> Reindexar
          {reindexed != null && <Badge variant="success" className="ml-1">{reindexed}</Badge>}
        </Button>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="space-y-2">
          {caps.length === 0 && (
            <p className="text-sm text-muted-foreground">Nenhuma capacidade cadastrada.</p>
          )}
          {caps.map((c) => (
            <div key={c.id} className="flex items-start gap-3 rounded-md border p-3">
              <Switch checked={c.ativo} onCheckedChange={() => toggle(c)} className="mt-1" />
              <div className="flex-1 min-w-0">
                <div className="font-medium text-sm">{c.titulo}</div>
                <div className="text-sm text-muted-foreground line-clamp-2">{c.descricao}</div>
              </div>
              <Button variant="ghost" size="icon" className="size-8 text-muted-foreground"
                onClick={() => remove(c)}>
                <Trash2 className="size-4" />
              </Button>
            </div>
          ))}
        </div>

        <div className="rounded-md border border-dashed p-3 space-y-2">
          <Label>Nova capacidade</Label>
          <Input placeholder="Título (ex: Coleta seletiva)" value={titulo}
            onChange={(e) => setTitulo(e.target.value)} />
          <Textarea placeholder="Descrição detalhada do serviço…" rows={2} value={descricao}
            onChange={(e) => setDescricao(e.target.value)} />
          <Button size="sm" onClick={add} disabled={busy || !titulo.trim()}>
            <Plus className="size-4" /> Adicionar
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

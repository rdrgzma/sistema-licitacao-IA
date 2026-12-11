import { useEffect, useState } from "react"
import { useNavigate } from "react-router-dom"
import { CheckCircle2, XCircle, Clock, Trophy } from "lucide-react"
import { decidirEdital, listEditais } from "@/api/editais"
import type { DecisionStage, EditalListItem } from "@/lib/types"
import { DECISAO_LABEL, DECISAO_VARIANT, brl } from "@/lib/format"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"

const COLUMNS: {
  stage: DecisionStage; title: string; icon: React.ElementType; header: string; pill: string
}[] = [
  { stage: "pendente", title: "Pendente", icon: Clock,
    header: "bg-amber-400 text-amber-950", pill: "bg-amber-950/15 text-amber-950" },
  { stage: "vamos_participar", title: "Vamos participar", icon: CheckCircle2,
    header: "bg-emerald-500 text-white", pill: "bg-white/25 text-white" },
  { stage: "ganhamos", title: "Ganhamos", icon: Trophy,
    header: "bg-blue-600 text-white", pill: "bg-white/25 text-white" },
  { stage: "nao_vamos", title: "Não vamos", icon: XCircle,
    header: "bg-rose-500 text-white", pill: "bg-white/25 text-white" },
]

// Para onde cada card pode ser movido (rótulo + estágio destino + cor do botão).
const MOVES: Record<DecisionStage, { to: DecisionStage; label: string; icon: React.ElementType; cls: string }[]> = {
  pendente: [
    { to: "vamos_participar", label: "Vamos", icon: CheckCircle2, cls: "text-emerald-600" },
    { to: "nao_vamos", label: "Não", icon: XCircle, cls: "text-rose-600" },
  ],
  vamos_participar: [
    { to: "ganhamos", label: "Ganhamos", icon: Trophy, cls: "text-blue-600" },
    { to: "nao_vamos", label: "Não", icon: XCircle, cls: "text-rose-600" },
    { to: "pendente", label: "Pendente", icon: Clock, cls: "text-muted-foreground" },
  ],
  ganhamos: [
    { to: "vamos_participar", label: "Voltar", icon: CheckCircle2, cls: "text-emerald-600" },
  ],
  nao_vamos: [
    { to: "vamos_participar", label: "Vamos", icon: CheckCircle2, cls: "text-emerald-600" },
    { to: "pendente", label: "Pendente", icon: Clock, cls: "text-muted-foreground" },
  ],
}

type Board = Record<DecisionStage, EditalListItem[]>

export default function Pipeline() {
  const navigate = useNavigate()
  const [board, setBoard] = useState<Board | null>(null)
  const [loading, setLoading] = useState(true)

  async function load() {
    const [pend, vamos, ganhou, nao] = await Promise.all([
      listEditais({ decision_stage: "pendente", status: "analisado" }),
      listEditais({ decision_stage: "vamos_participar" }),
      listEditais({ decision_stage: "ganhamos" }),
      listEditais({ decision_stage: "nao_vamos" }),
    ])
    setBoard({
      pendente: pend.results,
      vamos_participar: vamos.results,
      ganhamos: ganhou.results,
      nao_vamos: nao.results,
    })
    setLoading(false)
  }
  useEffect(() => { load() }, [])

  async function move(e: EditalListItem, to: DecisionStage) {
    await decidirEdital(e.id, to)
    load()
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Pipeline da Diretoria</h1>
        <p className="text-sm text-muted-foreground">
          Decida quais editais analisados a empresa vai disputar.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {COLUMNS.map(({ stage, title, icon: Icon, header, pill }) => (
          <div key={stage} className="flex flex-col h-[calc(100vh-14rem)] rounded-lg border bg-muted/30 overflow-hidden">
            {/* Cabeçalho em box sólido colorido (fixo) */}
            <div className={`shrink-0 flex items-center justify-between px-4 py-3 font-semibold ${header}`}>
              <div className="flex items-center gap-2 uppercase tracking-wide text-sm">
                <Icon className="size-4" /> {title}
              </div>
              <span className={`rounded-full px-2.5 py-0.5 text-sm font-bold ${pill}`}>
                {board?.[stage].length ?? 0}
              </span>
            </div>

            {/* Corpo rola por dentro (estilo Trello) */}
            <div className="flex-1 min-h-0 space-y-3 overflow-y-auto p-3">
              {loading && <Skeleton className="h-24 w-full" />}
              {!loading && board?.[stage].length === 0 && (
                <p className="text-center text-xs text-muted-foreground py-8">Vazio</p>
              )}
              {board?.[stage].map((e) => (
                <Card key={e.id} className="p-3 space-y-2">
                  <p
                    className="text-sm font-medium line-clamp-2 cursor-pointer hover:text-primary"
                    onClick={() => navigate(`/editais/${e.id}`)}
                  >
                    {e.objeto}
                  </p>
                  <div className="flex items-center justify-between text-xs text-muted-foreground">
                    <span>{e.municipio}/{e.uf}</span>
                    <span>{brl(e.valor_estimado)}</span>
                  </div>
                  {e.decisao && (
                    <Badge variant={DECISAO_VARIANT[e.decisao]}>
                      {DECISAO_LABEL[e.decisao]} {e.precisao != null && `· ${e.precisao}%`}
                    </Badge>
                  )}
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {MOVES[stage].map(({ to, label, icon: MIcon, cls }) => (
                      <Button key={to} size="sm" variant="outline" className="h-7 px-2 text-xs"
                        title={`Mover para ${label}`}
                        onClick={() => move(e, to)}>
                        <MIcon className={`size-3.5 ${cls}`} /> {label}
                      </Button>
                    ))}
                  </div>
                </Card>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

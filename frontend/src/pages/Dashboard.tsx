import { useEffect, useState } from "react"
import {
  Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts"
import { FileText, CheckCircle2, Clock, Gauge, ShieldCheck } from "lucide-react"
import { getStats } from "@/api/editais"
import type { DashboardStats } from "@/lib/types"
import { DECISAO_LABEL, STATUS_LABEL } from "@/lib/format"
import { useAuth } from "@/context/AuthContext"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"

const DECISAO_COLORS: Record<string, string> = {
  pode_participar: "#16a34a",
  nao_pode: "#e11d48",
  inconclusivo: "#f59e0b",
}

export default function Dashboard() {
  const { user } = useAuth()
  const [stats, setStats] = useState<DashboardStats | null>(null)

  useEffect(() => { getStats().then(setStats) }, [])

  if (!stats) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-64" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-28" />)}
        </div>
        <Skeleton className="h-72" />
      </div>
    )
  }

  const cards = [
    { label: "Editais processados", value: stats.analisados, icon: FileText },
    { label: "Aptos a participar", value: stats.aptos, icon: CheckCircle2 },
    { label: "Pendentes de decisão", value: stats.pendentes_decisao, icon: Clock },
    { label: "Precisão média", value: stats.precisao_media != null ? `${stats.precisao_media}%` : "—", icon: Gauge },
  ]

  const decisaoData = Object.entries(stats.por_decisao).map(([k, v]) => ({
    name: DECISAO_LABEL[k as keyof typeof DECISAO_LABEL] ?? k,
    key: k,
    value: v,
  }))
  const statusData = Object.entries(stats.por_status).map(([k, v]) => ({
    name: STATUS_LABEL[k as keyof typeof STATUS_LABEL] ?? k,
    value: v,
  }))

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          Olá, {user?.full_name.split(" ")[0]}
        </h1>
        <p className="text-sm text-muted-foreground">
          Visão geral da operação de licitações — {stats.total} editais na base.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map(({ label, value, icon: Icon }) => (
          <Card key={label}>
            <CardHeader className="flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{label}</CardTitle>
              <Icon className="size-4 text-muted-foreground" />
            </CardHeader>
            <CardContent><div className="text-3xl font-bold">{value}</div></CardContent>
          </Card>
        ))}
      </div>

      {stats.feedback_acuracia != null && (
        <Card className="border-primary/30 bg-primary/5">
          <CardContent className="flex flex-wrap items-center gap-x-8 gap-y-2 py-5">
            <div className="flex items-center gap-3">
              <span className="flex size-11 items-center justify-center rounded-lg bg-primary/15 text-primary">
                <ShieldCheck className="size-6" />
              </span>
              <div>
                <div className="text-sm text-muted-foreground">Acurácia validada pela diretoria</div>
                <div className="text-3xl font-bold text-primary">{stats.feedback_acuracia}%</div>
              </div>
            </div>
            <div className="text-sm text-muted-foreground">
              Baseado em <strong>{stats.feedback_avaliados}</strong> análises revisadas pela equipe.
            </div>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Decisão da IA</CardTitle></CardHeader>
          <CardContent>
            {decisaoData.length === 0 ? (
              <Empty />
            ) : (
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie data={decisaoData} dataKey="value" nameKey="name" innerRadius={60} outerRadius={100} paddingAngle={2}>
                    {decisaoData.map((d) => (
                      <Cell key={d.key} fill={DECISAO_COLORS[d.key] ?? "#94a3b8"} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            )}
            <Legend data={decisaoData.map((d) => ({ name: d.name, color: DECISAO_COLORS[d.key] ?? "#94a3b8", value: d.value }))} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Editais por UF (top 8)</CardTitle></CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={stats.top_uf}>
                <XAxis dataKey="uf" tickLine={false} axisLine={false} fontSize={12} />
                <YAxis tickLine={false} axisLine={false} fontSize={12} width={28} />
                <Tooltip cursor={{ fill: "rgba(0,0,0,0.04)" }} />
                <Bar dataKey="n" fill="var(--primary)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle>Fila de análise por status</CardTitle></CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={statusData} layout="vertical">
              <XAxis type="number" tickLine={false} axisLine={false} fontSize={12} />
              <YAxis type="category" dataKey="name" tickLine={false} axisLine={false} fontSize={12} width={90} />
              <Tooltip cursor={{ fill: "rgba(0,0,0,0.04)" }} />
              <Bar dataKey="value" fill="var(--chart-2)" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  )
}

function Empty() {
  return (
    <div className="h-[260px] flex items-center justify-center text-sm text-muted-foreground">
      Sem análises ainda. Rode a análise dos editais.
    </div>
  )
}

function Legend({ data }: { data: { name: string; color: string; value: number }[] }) {
  if (data.length === 0) return null
  return (
    <div className="mt-3 flex flex-wrap justify-center gap-4 text-sm">
      {data.map((d) => (
        <div key={d.name} className="flex items-center gap-1.5">
          <span className="size-3 rounded-sm" style={{ background: d.color }} />
          <span className="text-muted-foreground">{d.name}</span>
          <span className="font-medium">{d.value}</span>
        </div>
      ))}
    </div>
  )
}

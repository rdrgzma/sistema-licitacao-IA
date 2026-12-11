import { useEffect, useState } from "react"
import { Users, Plus, Pencil, Trash2 } from "lucide-react"
import {
  createUser, deleteUser, listUsers, updateUser, ROLE_OPTS, type ManagedUser,
} from "@/api/users"
import type { Role } from "@/context/AuthContext"
import { useAuth } from "@/context/AuthContext"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { Card } from "@/components/ui/card"
import { Switch } from "@/components/ui/switch"
import { Skeleton } from "@/components/ui/skeleton"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select"
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table"
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogClose,
} from "@/components/ui/dialog"

interface Editing extends Partial<ManagedUser> { password?: string }

const ROLE_VARIANT: Record<Role, "default" | "secondary" | "outline"> = {
  admin: "default",
  diretoria: "secondary",
  licitacao: "outline",
}

export default function Usuarios() {
  const { user: me } = useAuth()
  const [users, setUsers] = useState<ManagedUser[]>([])
  const [loading, setLoading] = useState(true)
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<Editing | null>(null)
  const [error, setError] = useState("")

  async function load() {
    setLoading(true)
    try { setUsers((await listUsers()).results) }
    finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])

  function openNew() {
    setError("")
    setEditing({ full_name: "", email: "", role: "licitacao", is_active: true, password: "" })
    setOpen(true)
  }
  function openEdit(u: ManagedUser) {
    setError("")
    setEditing({ ...u, password: "" })
    setOpen(true)
  }

  async function save() {
    if (!editing) return
    setError("")
    try {
      if (editing.id) {
        const payload: Editing = {
          full_name: editing.full_name, role: editing.role, is_active: editing.is_active,
        }
        if (editing.password) payload.password = editing.password
        await updateUser(editing.id, payload)
      } else {
        await createUser({
          email: editing.email!, full_name: editing.full_name!,
          role: editing.role as Role, password: editing.password!, is_active: editing.is_active,
        })
      }
      setOpen(false); setEditing(null); load()
    } catch (e: any) {
      const data = e?.response?.data
      setError(typeof data === "object" ? Object.values(data).flat().join(" ") : "Erro ao salvar.")
    }
  }

  async function remove(u: ManagedUser) {
    if (u.id === me?.id) return
    if (!confirm(`Remover o usuário ${u.full_name}?`)) return
    await deleteUser(u.id); load()
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <span className="flex size-10 items-center justify-center rounded-lg bg-primary/10 text-primary">
            <Users className="size-5" />
          </span>
          <div>
            <h1 className="text-2xl font-semibold tracking-tight">Usuários</h1>
            <p className="text-sm text-muted-foreground">Gestão de acesso e papéis da equipe.</p>
          </div>
        </div>
        <Button onClick={openNew}><Plus className="size-4" /> Novo usuário</Button>
      </div>

      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Nome</TableHead>
              <TableHead>E-mail</TableHead>
              <TableHead>Papel</TableHead>
              <TableHead>Ativo</TableHead>
              <TableHead className="text-right">Ações</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {loading && (
              <TableRow><TableCell colSpan={5}><Skeleton className="h-5 w-full" /></TableCell></TableRow>
            )}
            {!loading && users.map((u) => (
              <TableRow key={u.id}>
                <TableCell className="font-medium">
                  {u.full_name} {u.id === me?.id && <span className="text-xs text-muted-foreground">(você)</span>}
                </TableCell>
                <TableCell>{u.email}</TableCell>
                <TableCell>
                  <Badge variant={ROLE_VARIANT[u.role]}>
                    {ROLE_OPTS.find((r) => r.value === u.role)?.label}
                  </Badge>
                </TableCell>
                <TableCell>
                  {u.is_active
                    ? <Badge variant="success">Ativo</Badge>
                    : <Badge variant="destructive">Inativo</Badge>}
                </TableCell>
                <TableCell className="text-right">
                  <Button variant="ghost" size="icon" className="size-8" onClick={() => openEdit(u)}>
                    <Pencil className="size-4" />
                  </Button>
                  <Button variant="ghost" size="icon" className="size-8 text-muted-foreground"
                    disabled={u.id === me?.id} onClick={() => remove(u)}>
                    <Trash2 className="size-4" />
                  </Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editing?.id ? "Editar usuário" : "Novo usuário"}</DialogTitle>
          </DialogHeader>
          {editing && (
            <div className="space-y-4">
              <div className="space-y-2">
                <Label>Nome completo</Label>
                <Input value={editing.full_name ?? ""}
                  onChange={(e) => setEditing({ ...editing, full_name: e.target.value })} />
              </div>
              <div className="space-y-2">
                <Label>E-mail</Label>
                <Input type="email" value={editing.email ?? ""} disabled={!!editing.id}
                  onChange={(e) => setEditing({ ...editing, email: e.target.value })} />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-2">
                  <Label>Papel</Label>
                  <Select value={editing.role} onValueChange={(v) => setEditing({ ...editing, role: v as Role })}>
                    <SelectTrigger><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {ROLE_OPTS.map((r) => <SelectItem key={r.value} value={r.value}>{r.label}</SelectItem>)}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label>{editing.id ? "Nova senha (opcional)" : "Senha"}</Label>
                  <Input type="password" value={editing.password ?? ""}
                    onChange={(e) => setEditing({ ...editing, password: e.target.value })} />
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Switch checked={editing.is_active ?? true}
                  onCheckedChange={(v) => setEditing({ ...editing, is_active: v })} />
                <Label>Usuário ativo</Label>
              </div>
              {error && <p className="text-sm text-destructive">{error}</p>}
              <div className="flex justify-end gap-2 pt-2">
                <DialogClose asChild><Button variant="outline">Cancelar</Button></DialogClose>
                <Button onClick={save}
                  disabled={!editing.full_name || (!editing.id && (!editing.email || !editing.password))}>
                  Salvar
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}

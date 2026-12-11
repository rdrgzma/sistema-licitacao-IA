import { NavLink, Outlet } from "react-router-dom"
import {
  LayoutDashboard,
  FileText,
  KanbanSquare,
  Bot,
  Users,
  Gavel,
  Moon,
  Sun,
  LogOut,
} from "lucide-react"
import type { Role } from "@/context/AuthContext"
import { useAuth } from "@/context/AuthContext"
import { useTheme } from "@/context/ThemeContext"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import { APP_NAME } from "@/lib/brand"

interface NavItem {
  to: string
  label: string
  icon: React.ElementType
  roles?: Role[]
}

const NAV: NavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/editais", label: "Editais", icon: FileText },
  { to: "/pipeline", label: "Pipeline da Diretoria", icon: KanbanSquare, roles: ["diretoria", "admin"] },
  { to: "/agente", label: "Configuração do Agente", icon: Bot, roles: ["admin"] },
  { to: "/usuarios", label: "Usuários", icon: Users, roles: ["admin"] },
]

const ROLE_LABEL: Record<Role, string> = {
  admin: "Administrador",
  diretoria: "Diretoria",
  licitacao: "Licitação",
}

export default function AppShell() {
  const { user, logout } = useAuth()
  const { theme, toggle } = useTheme()
  const items = NAV.filter((i) => !i.roles || (user && i.roles.includes(user.role)))

  return (
    <div className="min-h-screen flex bg-background">
      <aside className="w-64 shrink-0 border-r bg-sidebar flex flex-col">
        <div className="h-16 flex items-center gap-2 px-6 border-b font-semibold text-sidebar-foreground">
          <span className="flex size-8 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <Gavel className="size-5" />
          </span>
          {APP_NAME}
        </div>
        <nav className="flex-1 p-3 space-y-1">
          {items.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-sidebar-primary text-sidebar-primary-foreground"
                    : "text-sidebar-foreground/70 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
                )
              }
            >
              <Icon className="size-4" />
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b flex items-center justify-end gap-3 px-6">
          <Button variant="ghost" size="icon" onClick={toggle} aria-label="Alternar tema">
            {theme === "dark" ? <Sun className="size-4" /> : <Moon className="size-4" />}
          </Button>
          <div className="text-right leading-tight">
            <div className="text-sm font-medium">{user?.full_name}</div>
            <div className="text-xs text-muted-foreground">
              {user && ROLE_LABEL[user.role]}
            </div>
          </div>
          <Button variant="outline" size="icon" onClick={logout} aria-label="Sair">
            <LogOut className="size-4" />
          </Button>
        </header>
        <main className="flex-1 p-6 overflow-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

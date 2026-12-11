import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom"
import { AuthProvider } from "@/context/AuthContext"
import { ThemeProvider } from "@/context/ThemeContext"
import ProtectedRoute from "@/components/ProtectedRoute"
import AppShell from "@/components/layout/AppShell"
import Login from "@/pages/Login"
import Dashboard from "@/pages/Dashboard"
import Editais from "@/pages/Editais"
import EditalDetail from "@/pages/EditalDetail"
import Pipeline from "@/pages/Pipeline"
import AgenteConfig from "@/pages/AgenteConfig"
import Usuarios from "@/pages/Usuarios"

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<Login />} />

            <Route element={<ProtectedRoute />}>
              <Route element={<AppShell />}>
                <Route index element={<Dashboard />} />
                <Route path="editais" element={<Editais />} />
                <Route path="editais/:id" element={<EditalDetail />} />
              </Route>
            </Route>

            <Route element={<ProtectedRoute roles={["diretoria", "admin"]} />}>
              <Route element={<AppShell />}>
                <Route path="pipeline" element={<Pipeline />} />
              </Route>
            </Route>

            <Route element={<ProtectedRoute roles={["admin"]} />}>
              <Route element={<AppShell />}>
                <Route path="agente" element={<AgenteConfig />} />
                <Route path="usuarios" element={<Usuarios />} />
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  )
}

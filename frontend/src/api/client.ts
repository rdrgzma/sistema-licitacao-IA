import axios from "axios"

const ACCESS_KEY = "licitacao_access"
const REFRESH_KEY = "licitacao_refresh"

export const tokenStore = {
  get access() {
    return localStorage.getItem(ACCESS_KEY)
  },
  get refresh() {
    return localStorage.getItem(REFRESH_KEY)
  },
  set(access: string, refresh?: string) {
    localStorage.setItem(ACCESS_KEY, access)
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh)
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY)
    localStorage.removeItem(REFRESH_KEY)
  },
}

export const api = axios.create({ baseURL: "/api" })

api.interceptors.request.use((config) => {
  const token = tokenStore.access
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

let refreshing: Promise<string> | null = null

async function refreshAccess(): Promise<string> {
  const refresh = tokenStore.refresh
  if (!refresh) throw new Error("no refresh token")
  const { data } = await axios.post("/api/auth/refresh/", { refresh })
  tokenStore.set(data.access, data.refresh)
  return data.access
}

api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config
    const status = error.response?.status
    if (status === 401 && !original._retry && tokenStore.refresh) {
      original._retry = true
      try {
        refreshing = refreshing ?? refreshAccess()
        const newAccess = await refreshing
        refreshing = null
        original.headers.Authorization = `Bearer ${newAccess}`
        return api(original)
      } catch {
        refreshing = null
        tokenStore.clear()
        if (location.pathname !== "/login") location.href = "/login"
      }
    }
    return Promise.reject(error)
  }
)

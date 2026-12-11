export type AnalysisStatus = "pendente" | "na_fila" | "analisando" | "analisado" | "erro"
export type DecisionStage = "pendente" | "vamos_participar" | "nao_vamos" | "ganhamos"
export type Decisao = "pode_participar" | "nao_pode" | "inconclusivo"

export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface Analise {
  id: number
  decisao: Decisao
  precisao: number
  resumo_executivo: string
  pontos_relevantes: string[]
  servicos_identificados: string[]
  justificativa: string
  modo: string
  modelo_decisao: string
  capacidades_usadas: string[]
  triagem_aprovada: boolean
  criado_em: string
  feedback_correto: boolean | null
  feedback_decisao_correta: string
  feedback_comentario: string
  feedback_por_nome: string | null
  feedback_em: string | null
}

export interface EditalArquivo {
  id: number
  titulo: string
  tipo_documento: string
  url_origem: string
  arquivo: string | null
  baixado: boolean
}

export interface EditalListItem {
  id: number
  numero_controle_pncp: string
  objeto: string
  orgao_razao_social: string
  municipio: string
  uf: string
  modalidade_nome: string
  valor_estimado: string | null
  data_publicacao: string | null
  data_encerramento_proposta: string | null
  status: AnalysisStatus
  decision_stage: DecisionStage
  decisao: Decisao | null
  precisao: number | null
}

export interface EditalDetail extends EditalListItem {
  orgao_cnpj: string
  situacao: string
  link_origem: string
  arquivos: EditalArquivo[]
  analise: Analise | null
}

export interface DashboardStats {
  total: number
  por_status: Record<string, number>
  por_stage: Record<string, number>
  por_decisao: Record<string, number>
  top_uf: { uf: string; n: number }[]
  analisados: number
  aptos: number
  pendentes_decisao: number
  precisao_media: number | null
  feedback_avaliados: number
  feedback_acuracia: number | null
}

export interface AgentConfig {
  id: number
  nome: string
  nome_empresa: string
  instrucoes: string
  criterios_decisao: string
  termos_area: string
  termos_fora: string
  limiar_precisao: number
  modelo_triagem: string
  modelo_decisao: string
  openai_configurado: boolean
  atualizado_em: string
}

export interface Capability {
  id: number
  titulo: string
  descricao: string
  ativo: boolean
}

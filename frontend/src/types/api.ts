export type Perfil =
  | 'Administrador'
  | 'Gestor Estratégico'
  | 'Gestor de Unidade'
  | 'Colaborador'
  | 'Consulta'

export type CategoriaPessoa =
  | 'Instituição'
  | 'Unidade'
  | 'Curso'
  | 'Docente'
  | 'Técnico'
  | 'Aluno'
  | 'Tercerizado'
  | 'Externo'

export type TipoPessoa = 'Física' | 'Jurídica' | 'Não Informada'
export type Genero = 'Masculino' | 'Feminino' | 'Outro' | 'Não Informado'
export type Consecucao = 'Concluída' | 'Não concluída'

export interface ApiErrorBody {
  error: {
    code: string
    message: string
  }
}

export interface Page<T> {
  items: T[]
  total: number
  limit: number
  offset: number
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in_minutes: number
  perfil: Perfil
}

export interface CurrentUser {
  id_pessoa: number
  email: string
  nome: string | null
  id_unidade: number
  categoria: CategoriaPessoa
  perfil: Perfil
  pode_alterar_percentual: boolean
}

export interface MensagemOut {
  message: string
}

export interface Pdi {
  id_pdi: number
  ano_inicio: number
  ano_fim: number
  nome: string | null
  quantidade_objetivos: number
  media_percentual: string | number
  data_lancamento: string | null
  data_ultima_atualizacao: string | null
}

export interface Objetivo {
  id_objetivo: number
  codigo: string
  descricao: string
  macroprocesso: string
  id_pdi: number
}

export interface Meta {
  id_meta: number
  id_objetivo: number
  codigo: string
  descricao: string
  prazo_sugerido: string | null
  percentual_andamento?: string | number | null
  percentual_automatico?: string | number | null
  percentual_manual?: boolean
  percentual_manual_por?: number | null
  percentual_manual_por_nome?: string | null
  percentual_manual_em?: string | null
}

export interface Indicador {
  id_indicador: number
  id_meta: number
  descricao: string
  forma_calculo: string | null
  periodicidade: string | null
}

export interface Planejamento {
  idplanejamento: number
  pessoa_id_pessoa: number
  nome: string | null
  descricao: string | null
  data_lancamento: string | null
  data_ultima_atualizacao: string | null
}

export interface PlanejamentoObjetivo {
  id_planejamento_meta: number
  planejamento_idplanejamento: number
  objetivos_estrategicos_id_objetivo: number
  prazo_final: number
  id_unidade: number | null
  nome_unidade?: string | null
  percentual_andamento: string | number
  percentual_automatico?: string | number | null
  percentual_manual?: boolean
  percentual_manual_por?: number | null
  percentual_manual_por_nome?: string | null
  percentual_manual_em?: string | null
  consecucao: Consecucao | null
  codigo_objetivo: string | null
  data_lancamento: string | null
  data_ultima_atualizacao: string | null
}

export interface PlanejamentoObjetivoResumo {
  id_objetivo: number
  codigo_objetivo: string | null
  percentual_automatico: string | number
  itens: PlanejamentoObjetivo[]
}

export interface ExecucaoIndicador {
  idexecucao_meta_indicador: number
  indicadores_id_indicador: number
  percentual_de_andamento: string | number | null
}

export interface Execucao {
  meta_indicadorcol: number
  pessoa_meta_id_pessoa_meta: number
  objetivo_metas_id_meta: number
  percentual_de_andamento: string | number | null
  Id_meta_indicador: string | null
  comprovante_path: string | null
  anexo_path: string | null
  data_lancamento: string | null
  indicadores: ExecucaoIndicador[]
}

export interface Dashboard {
  totais: {
    objetivos: number
    metas: number
    indicadores: number
    planejamentos_objetivo: number
  }
  andamento: {
    media_percentual: string | number
    concluidas: number
    nao_concluidas: number
  }
  notificacoes_nao_lidas: number
  execucoes_recentes: Execucao[]
}

export interface PessoaFisica {
  cpf: string
  rg: string | null
  data_nascimento: string
  genero: Genero
}

export interface PessoaJuridica {
  cnpj: string | null
  razao_social: string | null
  nome_fantasia: string | null
}

export interface Unidade {
  id_unidade: number
  nome: string
  razao_social: string | null
  nome_fantasia: string | null
  cnpj: string | null
}

export interface Usuario {
  id_pessoa: number
  email: string
  nome: string | null
  id_unidade: number
  categoria: CategoriaPessoa
  tipo: TipoPessoa | null
  perfil: Perfil
  fisica: PessoaFisica | null
  juridica: PessoaJuridica | null
}

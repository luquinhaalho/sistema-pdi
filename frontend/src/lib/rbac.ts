import type { Perfil } from '../types/api'

export const PERFIS_CATALOGO: Perfil[] = ['Administrador', 'Gestor Estratégico']
export const PERFIS_PLANEJAMENTO: Perfil[] = [
  'Administrador',
  'Gestor Estratégico',
  'Gestor de Unidade',
]
export const PERFIS_LANCAMENTO: Perfil[] = [
  'Administrador',
  'Gestor Estratégico',
  'Gestor de Unidade',
  'Colaborador',
]

export function pode(perfil: Perfil | undefined, lista: Perfil[]) {
  return !!perfil && lista.includes(perfil)
}

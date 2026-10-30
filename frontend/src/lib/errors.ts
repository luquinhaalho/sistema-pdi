import axios from 'axios'
import type { ApiErrorBody } from '../types/api'

export function mensagemErro(err: unknown, fallback = 'Não foi possível concluir a operação.'): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as ApiErrorBody | undefined
    if (data?.error?.message) return data.error.message
    if (err.message === 'Network Error') {
      return 'API indisponível. Confira se o backend está em http://127.0.0.1:8000.'
    }
  }
  if (err instanceof Error && err.message) return err.message
  return fallback
}

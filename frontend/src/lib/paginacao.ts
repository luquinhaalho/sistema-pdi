import { api } from './api'
import type { Page } from '../types/api'

/** A API aceita no máximo 200 por página (`Limit` no backend). */
const PAGE_LIMIT = 200

export async function carregarTodasPaginas<T>(path: string): Promise<T[]> {
  const items: T[] = []
  let offset = 0
  for (;;) {
    const { data } = await api.get<Page<T>>(path, {
      params: { limit: PAGE_LIMIT, offset },
    })
    items.push(...data.items)
    if (items.length >= data.total || data.items.length === 0) break
    offset += PAGE_LIMIT
  }
  return items
}

import { useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { Alert } from '../components/ui/Alert'
import { PageHeader } from '../components/ui/PageHeader'
import { Spinner } from '../components/ui/Spinner'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import { mensagemErro } from '../lib/errors'

interface FeedbackItem {
  id_feedback: number
  nota: number
  comentario: string | null
  pagina: string
  pessoa_id: number | null
  nome_pessoa: string | null
  email_pessoa: string | null
  data_lancamento: string | null
}

interface FeedbackResumo {
  total: number
  por_nota: { nota: number; total: number }[]
  itens: FeedbackItem[]
}

const EMOJIS: Record<number, string> = {
  1: '😢',
  2: '😕',
  3: '😐',
  4: '🙂',
  5: '😄',
}

export function FeedbacksPage() {
  const { user } = useAuth()
  const isAdmin = user?.perfil === 'Administrador'
  const [data, setData] = useState<FeedbackResumo | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!isAdmin) return
    let alive = true
    ;(async () => {
      try {
        const { data: payload } = await api.get<FeedbackResumo>('/feedbacks', {
          params: { limit: 200 },
        })
        if (alive) setData(payload)
      } catch (err) {
        if (alive) setError(mensagemErro(err))
      } finally {
        if (alive) setLoading(false)
      }
    })()
    return () => {
      alive = false
    }
  }, [isAdmin])

  if (!isAdmin) return <Navigate to="/" replace />

  return (
    <div>
      <PageHeader
        title="Feedbacks"
        description="Resumo das avaliações enviadas pelos usuários autenticados."
      />
      {error ? (
        <div className="mb-4">
          <Alert>{error}</Alert>
        </div>
      ) : null}
      {loading ? (
        <Spinner />
      ) : data ? (
        <>
          <p className="mb-4 text-sm text-ufj-muted">
            Total de respostas: <strong className="text-ufj-ink">{data.total}</strong>
          </p>
          <div className="mb-6 grid gap-3 sm:grid-cols-5">
            {data.por_nota.map((item) => (
              <div key={item.nota} className="border border-ufj-line bg-white px-3 py-4 text-center">
                <p className="text-2xl" aria-hidden>
                  {EMOJIS[item.nota]}
                </p>
                <p className="mt-2 font-display text-2xl font-semibold text-ufj-blue">{item.total}</p>
                <p className="text-xs text-ufj-muted">nota {item.nota}</p>
              </div>
            ))}
          </div>

          <div className="overflow-x-auto border border-ufj-line bg-white">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-ufj-blue-soft text-ufj-blue-dark">
                <tr>
                  <th className="px-3 py-2">Nota</th>
                  <th className="px-3 py-2">Comentário</th>
                  <th className="px-3 py-2">Página</th>
                  <th className="px-3 py-2">Usuário</th>
                  <th className="px-3 py-2">Data</th>
                </tr>
              </thead>
              <tbody>
                {data.itens.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-3 py-6 text-ufj-muted">
                      Nenhum feedback ainda.
                    </td>
                  </tr>
                ) : (
                  data.itens.map((item) => (
                    <tr key={item.id_feedback} className="border-t border-ufj-line align-top">
                      <td className="px-3 py-2 whitespace-nowrap">
                        <span className="text-lg" title={`Nota ${item.nota}`}>
                          {EMOJIS[item.nota]}
                        </span>{' '}
                        <span className="text-ufj-muted">{item.nota}</span>
                      </td>
                      <td className="px-3 py-2 max-w-md">
                        {item.comentario || <span className="text-ufj-muted">—</span>}
                      </td>
                      <td className="px-3 py-2 font-mono text-xs">{item.pagina}</td>
                      <td className="px-3 py-2">
                        {item.nome_pessoa || item.email_pessoa || (
                          <span className="text-ufj-muted">—</span>
                        )}
                        {item.email_pessoa && item.nome_pessoa ? (
                          <p className="text-xs text-ufj-muted">{item.email_pessoa}</p>
                        ) : null}
                      </td>
                      <td className="px-3 py-2 whitespace-nowrap">
                        {item.data_lancamento
                          ? new Date(item.data_lancamento).toLocaleString('pt-BR')
                          : '—'}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </>
      ) : null}
    </div>
  )
}

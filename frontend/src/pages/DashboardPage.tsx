import { useEffect, useState } from 'react'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { Alert } from '../components/ui/Alert'
import { PageHeader } from '../components/ui/PageHeader'
import { Spinner } from '../components/ui/Spinner'
import { api } from '../lib/api'
import { mensagemErro } from '../lib/errors'
import type { Dashboard } from '../types/api'

export function DashboardPage() {
  const [data, setData] = useState<Dashboard | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let alive = true
    ;(async () => {
      try {
        const { data: payload } = await api.get<Dashboard>('/dashboard')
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
  }, [])

  if (loading) return <Spinner />
  if (error) return <Alert>{error}</Alert>
  if (!data) return null

  const pie = [
    { name: 'Concluídas', value: data.andamento.concluidas, color: '#003399' },
    { name: 'Em andamento', value: data.andamento.nao_concluidas, color: '#0a0a0a' },
  ]

  return (
    <div>
      <PageHeader
        title="Painel"
        description="Resumo do monitoramento no recorte do seu perfil."
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {[
          ['Objetivos', data.totais.objetivos],
          ['Metas', data.totais.metas],
          ['Indicadores', data.totais.indicadores],
        ].map(([label, value]) => (
          <div key={String(label)} className="border border-ufj-line bg-white px-4 py-5">
            <p className="text-xs font-semibold uppercase tracking-wide text-ufj-muted">{label}</p>
            <p className="mt-2 font-display text-3xl font-semibold text-ufj-blue">{value}</p>
          </div>
        ))}
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <section className="border border-ufj-line bg-white p-4">
          <h2 className="font-display text-lg font-semibold text-ufj-blue-dark">Consecução</h2>
          <p className="mt-1 text-sm text-ufj-muted">
            Média de andamento: {Number(data.andamento.media_percentual).toFixed(1)}%
          </p>
          <div className="mt-4 h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={pie} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85}>
                  {pie.map((item) => (
                    <Cell key={item.name} fill={item.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <p className="text-sm text-ufj-muted">
            Notificações não lidas: <strong className="text-ufj-ink">{data.notificacoes_nao_lidas}</strong>
          </p>
        </section>

        <section className="border border-ufj-line bg-white p-4">
          <h2 className="font-display text-lg font-semibold text-ufj-blue-dark">Lançamentos recentes</h2>
          <ul className="mt-4 divide-y divide-ufj-line">
            {data.execucoes_recentes.length === 0 ? (
              <li className="py-6 text-sm text-ufj-muted">Nenhum lançamento recente.</li>
            ) : (
              data.execucoes_recentes.slice(0, 8).map((item) => (
                <li key={item.meta_indicadorcol} className="flex items-center justify-between gap-3 py-3 text-sm">
                  <div>
                    <p className="font-medium">Meta #{item.objetivo_metas_id_meta}</p>
                    <p className="text-ufj-muted">
                      {item.data_lancamento
                        ? new Date(item.data_lancamento).toLocaleString('pt-BR')
                        : 'Sem data'}
                    </p>
                  </div>
                  <span className="font-semibold text-ufj-blue">
                    {item.percentual_de_andamento != null
                      ? `${Number(item.percentual_de_andamento).toFixed(1)}%`
                      : '—'}
                  </span>
                </li>
              ))
            )}
          </ul>
        </section>
      </div>
    </div>
  )
}

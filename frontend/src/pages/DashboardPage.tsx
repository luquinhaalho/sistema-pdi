import { useEffect, useMemo, useRef, useState } from 'react'
import { toPng } from 'html-to-image'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { Alert } from '../components/ui/Alert'
import { Button, Label, Select } from '../components/ui/Field'
import { Modal } from '../components/ui/Modal'
import { PageHeader } from '../components/ui/PageHeader'
import { Spinner } from '../components/ui/Spinner'
import { api } from '../lib/api'
import { baixarArquivo, gerarHtmlEmbed } from '../lib/dashboardEmbed'
import { mensagemErro } from '../lib/errors'
import { carregarTodasPaginas } from '../lib/paginacao'
import type {
  Dashboard,
  Indicador,
  Meta,
  Objetivo,
  PlanejamentoObjetivo,
} from '../types/api'

interface Linha {
  id: number
  macroprocesso: string
  unidade: string
  objetivo: string
  idObjetivo: number
  percentual: number
  concluida: boolean
}

const porNome = (a: string, b: string) => a.localeCompare(b, 'pt-BR', { numeric: true })

export function DashboardPage() {
  const [data, setData] = useState<Dashboard | null>(null)
  const [objetivos, setObjetivos] = useState<Objetivo[]>([])
  const [metas, setMetas] = useState<Meta[]>([])
  const [indicadores, setIndicadores] = useState<Indicador[]>([])
  const [planejamentos, setPlanejamentos] = useState<PlanejamentoObjetivo[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const [filtroEixo, setFiltroEixo] = useState('')
  const [filtroUnidade, setFiltroUnidade] = useState('')
  const areaRef = useRef<HTMLDivElement>(null)
  const [exportando, setExportando] = useState(false)
  const [exportErro, setExportErro] = useState<string | null>(null)
  const [embedAberto, setEmbedAberto] = useState(false)
  const [copiado, setCopiado] = useState(false)

  useEffect(() => {
    let alive = true
    ;(async () => {
      try {
        const [resumo, objs, mts, inds, plans] = await Promise.all([
          api.get<Dashboard>('/dashboard').then((r) => r.data),
          carregarTodasPaginas<Objetivo>('/objetivos'),
          carregarTodasPaginas<Meta>('/metas'),
          carregarTodasPaginas<Indicador>('/indicadores'),
          carregarTodasPaginas<PlanejamentoObjetivo>('/planejamentos/objetivos'),
        ])
        if (!alive) return
        setData(resumo)
        setObjetivos(objs)
        setMetas(mts)
        setIndicadores(inds)
        setPlanejamentos(plans)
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

  const objetivoPorId = useMemo(() => {
    const map = new Map<number, Objetivo>()
    for (const o of objetivos) map.set(o.id_objetivo, o)
    return map
  }, [objetivos])

  const rotuloObjetivo = (o: Objetivo) => `${o.codigo} — ${o.descricao}`

  const linhas = useMemo<Linha[]>(
    () =>
      planejamentos.map((p) => {
        const obj = objetivoPorId.get(p.objetivos_estrategicos_id_objetivo)
        return {
          id: p.id_planejamento_meta,
          macroprocesso: obj?.macroprocesso || '—',
          unidade: p.nome_unidade || (p.id_unidade != null ? `#${p.id_unidade}` : '—'),
          objetivo: obj ? rotuloObjetivo(obj) : (p.codigo_objetivo ?? '—'),
          idObjetivo: p.objetivos_estrategicos_id_objetivo,
          percentual: Number(p.percentual_andamento) || 0,
          concluida: p.consecucao === 'Concluída',
        }
      }),
    [planejamentos, objetivoPorId],
  )

  const opcoesEixo = useMemo(
    () => [...new Set(objetivos.map((o) => o.macroprocesso || '—'))].sort(porNome),
    [objetivos],
  )
  const opcoesUnidade = useMemo(
    () => [...new Set(linhas.map((l) => l.unidade))].sort(porNome),
    [linhas],
  )

  const linhasVisiveis = useMemo(
    () =>
      linhas.filter(
        (l) =>
          (!filtroEixo || l.macroprocesso === filtroEixo) &&
          (!filtroUnidade || l.unidade === filtroUnidade),
      ),
    [linhas, filtroEixo, filtroUnidade],
  )

  const objetivosVisiveis = useMemo(() => {
    const idsComUnidade = filtroUnidade
      ? new Set(linhas.filter((l) => l.unidade === filtroUnidade).map((l) => l.idObjetivo))
      : null
    return objetivos.filter(
      (o) =>
        (!filtroEixo || (o.macroprocesso || '—') === filtroEixo) &&
        (idsComUnidade == null || idsComUnidade.has(o.id_objetivo)),
    )
  }, [objetivos, linhas, filtroEixo, filtroUnidade])

  const totais = useMemo(() => {
    const idsObj = new Set(objetivosVisiveis.map((o) => o.id_objetivo))
    const metasVis = metas.filter((m) => idsObj.has(m.id_objetivo))
    const idsMeta = new Set(metasVis.map((m) => m.id_meta))
    const inds = indicadores.filter((i) => idsMeta.has(i.id_meta))
    return { objetivos: idsObj.size, metas: metasVis.length, indicadores: inds.length }
  }, [objetivosVisiveis, metas, indicadores])

  const andamento = useMemo(() => {
    const concluidas = linhasVisiveis.filter((l) => l.concluida).length
    const media = linhasVisiveis.length
      ? linhasVisiveis.reduce((soma, l) => soma + l.percentual, 0) / linhasVisiveis.length
      : 0
    return { concluidas, emAndamento: linhasVisiveis.length - concluidas, media }
  }, [linhasVisiveis])

  const filtrosAtivos = !!(filtroEixo || filtroUnidade)

  const descricaoFiltros = useMemo(() => {
    const lista: string[] = []
    if (filtroEixo) lista.push(`Macroprocesso: ${filtroEixo}`)
    if (filtroUnidade) lista.push(`Unidade: ${filtroUnidade}`)
    return lista
  }, [filtroEixo, filtroUnidade])

  const codigoEmbed = useMemo(
    () =>
      gerarHtmlEmbed({
        titulo: 'Painel PDI — UFJ',
        geradoEm: new Date(),
        filtros: descricaoFiltros,
        totais,
        mediaPercentual: andamento.media,
        concluidas: andamento.concluidas,
        emAndamento: andamento.emAndamento,
        linhas: linhasVisiveis,
      }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [embedAberto, descricaoFiltros, totais, andamento, linhasVisiveis],
  )

  function limparFiltros() {
    setFiltroEixo('')
    setFiltroUnidade('')
  }

  async function exportarImagem() {
    if (!areaRef.current) return
    setExportando(true)
    setExportErro(null)
    try {
      const url = await toPng(areaRef.current, {
        pixelRatio: 2,
        backgroundColor: '#f5f7fb',
        cacheBust: true,
      })
      const blob = await (await fetch(url)).blob()
      baixarArquivo(`painel-pdi-${new Date().toISOString().slice(0, 10)}.png`, blob, 'image/png')
    } catch (err) {
      setExportErro(`Não foi possível gerar a imagem: ${mensagemErro(err)}`)
    } finally {
      setExportando(false)
    }
  }

  async function copiarCodigo() {
    try {
      await navigator.clipboard.writeText(codigoEmbed)
      setCopiado(true)
      window.setTimeout(() => setCopiado(false), 2000)
    } catch {
      setExportErro('Não foi possível copiar automaticamente. Selecione o código e copie manualmente.')
    }
  }

  if (loading) return <Spinner />
  if (error) return <Alert>{error}</Alert>
  if (!data) return null

  const pie = [
    { name: 'Concluídas', value: andamento.concluidas, color: '#003399' },
    { name: 'Em andamento', value: andamento.emAndamento, color: '#0a0a0a' },
  ]

  return (
    <div>
      <PageHeader
        title="Painel"
        description="Resumo do monitoramento no recorte do seu perfil."
        actions={
          <>
            <Button
              type="button"
              variant="secondary"
              onClick={() => void exportarImagem()}
              disabled={exportando}
            >
              {exportando ? 'Gerando imagem…' : 'Exportar imagem (PNG)'}
            </Button>
            <Button type="button" onClick={() => setEmbedAberto(true)}>
              Código para incorporar
            </Button>
          </>
        }
      />

      {exportErro ? (
        <div className="mb-4">
          <Alert>{exportErro}</Alert>
        </div>
      ) : null}

      <div className="mb-4 grid gap-3 border border-ufj-line bg-white p-3 sm:grid-cols-2">
        <div>
          <Label htmlFor="d-eixo">Macroprocesso</Label>
          <Select id="d-eixo" value={filtroEixo} onChange={(e) => setFiltroEixo(e.target.value)}>
            <option value="">Todos</option>
            {opcoesEixo.map((o) => (
              <option key={o} value={o}>
                {o}
              </option>
            ))}
          </Select>
        </div>
        <div>
          <Label htmlFor="d-unidade">Unidade responsável</Label>
          <Select
            id="d-unidade"
            value={filtroUnidade}
            onChange={(e) => setFiltroUnidade(e.target.value)}
          >
            <option value="">Todas</option>
            {opcoesUnidade.map((o) => (
              <option key={o} value={o}>
                {o}
              </option>
            ))}
          </Select>
        </div>
        <div className="flex items-center justify-between gap-3 sm:col-span-2">
          <span className="text-xs text-ufj-muted">
            {linhasVisiveis.length} de {linhas.length} registro(s) de andamento
          </span>
          {filtrosAtivos ? (
            <Button type="button" variant="ghost" onClick={limparFiltros}>
              Limpar filtros
            </Button>
          ) : null}
        </div>
      </div>

      <div ref={areaRef} className="bg-ufj-surface">
        {descricaoFiltros.length ? (
          <p className="mb-3 text-xs text-ufj-muted">Filtros: {descricaoFiltros.join(' · ')}</p>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[
            ['Objetivos', String(totais.objetivos)],
            ['Metas', String(totais.metas)],
            ['Indicadores', String(totais.indicadores)],
            ['Média de andamento', `${andamento.media.toFixed(1)}%`],
          ].map(([label, value]) => (
            <div key={label} className="border border-ufj-line bg-white px-4 py-5">
              <p className="text-xs font-semibold uppercase tracking-wide text-ufj-muted">{label}</p>
              <p className="mt-2 font-display text-3xl font-semibold text-ufj-blue">{value}</p>
            </div>
          ))}
        </div>

        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          <section className="border border-ufj-line bg-white p-4">
            <h2 className="font-display text-lg font-semibold text-ufj-blue-dark">Consecução</h2>
            <p className="mt-1 text-sm text-ufj-muted">
              Média de andamento: {andamento.media.toFixed(1)}%
            </p>
            <div className="mt-4 h-56">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pie}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={55}
                    outerRadius={85}
                    isAnimationActive={false}
                  >
                    {pie.map((item) => (
                      <Cell key={item.name} fill={item.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="flex flex-wrap gap-4 text-sm">
              {pie.map((item) => (
                <span key={item.name} className="inline-flex items-center gap-2">
                  <span className="inline-block h-2.5 w-2.5" style={{ background: item.color }} />
                  {item.name}: <strong>{item.value}</strong>
                </span>
              ))}
            </div>
            <p className="mt-2 text-sm text-ufj-muted">
              Notificações não lidas:{' '}
              <strong className="text-ufj-ink">{data.notificacoes_nao_lidas}</strong>
            </p>
          </section>

          <section className="border border-ufj-line bg-white p-4">
            <h2 className="font-display text-lg font-semibold text-ufj-blue-dark">
              Andamento por objetivo
            </h2>
            <div className="mt-4 max-h-80 overflow-auto">
              <table className="min-w-full text-left text-sm">
                <thead className="bg-ufj-blue-soft text-ufj-blue-dark">
                  <tr>
                    <th className="px-3 py-2">Macroprocesso</th>
                    <th className="px-3 py-2">Unidade</th>
                    <th className="px-3 py-2">Objetivo</th>
                    <th className="px-3 py-2">Percentual</th>
                  </tr>
                </thead>
                <tbody>
                  {linhasVisiveis.length === 0 ? (
                    <tr>
                      <td colSpan={4} className="px-3 py-6 text-center text-ufj-muted">
                        Nenhum dado para os filtros atuais.
                      </td>
                    </tr>
                  ) : (
                    linhasVisiveis.map((l) => (
                      <tr key={l.id} className="border-t border-ufj-line align-top">
                        <td className="px-3 py-2">{l.macroprocesso}</td>
                        <td className="px-3 py-2">{l.unidade}</td>
                        <td className="px-3 py-2">{l.objetivo}</td>
                        <td className="px-3 py-2 font-semibold text-ufj-blue">
                          {l.percentual.toFixed(1)}%
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </div>

      <section className="mt-6 border border-ufj-line bg-white p-4">
        <h2 className="font-display text-lg font-semibold text-ufj-blue-dark">
          Lançamentos recentes
        </h2>
        <ul className="mt-4 divide-y divide-ufj-line">
          {data.execucoes_recentes.length === 0 ? (
            <li className="py-6 text-sm text-ufj-muted">Nenhum lançamento recente.</li>
          ) : (
            data.execucoes_recentes.slice(0, 8).map((item) => (
              <li
                key={item.meta_indicadorcol}
                className="flex items-center justify-between gap-3 py-3 text-sm"
              >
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

      <Modal
        open={embedAberto}
        title="Incorporar painel em outro site"
        onClose={() => setEmbedAberto(false)}
        wide
      >
        <div className="space-y-3">
          <p className="text-sm text-ufj-muted">
            Código HTML autocontido (sem scripts nem dependências externas) com os dados e filtros
            atuais. Cole em qualquer página da faculdade. É uma foto do momento: para atualizar,
            gere o código novamente.
          </p>
          <div>
            <Label htmlFor="embed-codigo">Código HTML</Label>
            <textarea
              id="embed-codigo"
              readOnly
              value={codigoEmbed}
              onFocus={(e) => e.currentTarget.select()}
              className="h-40 w-full rounded border border-ufj-line bg-ufj-surface p-2 font-mono text-xs"
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="button" onClick={() => void copiarCodigo()}>
              {copiado ? 'Copiado!' : 'Copiar código'}
            </Button>
            <Button
              type="button"
              variant="secondary"
              onClick={() =>
                baixarArquivo(
                  `painel-pdi-${new Date().toISOString().slice(0, 10)}.html`,
                  `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Painel PDI — UFJ</title></head><body style="margin:0">${codigoEmbed}</body></html>`,
                  'text/html',
                )
              }
            >
              Baixar arquivo .html
            </Button>
          </div>
          <div>
            <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-ufj-muted">
              Pré-visualização
            </p>
            <iframe
              title="Pré-visualização do painel incorporável"
              srcDoc={codigoEmbed}
              sandbox=""
              className="h-96 w-full border border-ufj-line bg-white"
            />
          </div>
        </div>
      </Modal>
    </div>
  )
}

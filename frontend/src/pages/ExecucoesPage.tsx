import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Alert } from '../components/ui/Alert'
import { Button, Input, Label, Select } from '../components/ui/Field'
import { Modal } from '../components/ui/Modal'
import { PageHeader } from '../components/ui/PageHeader'
import { Spinner } from '../components/ui/Spinner'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import { mensagemErro } from '../lib/errors'
import { carregarTodasPaginas } from '../lib/paginacao'
import { PERFIS_LANCAMENTO, pode } from '../lib/rbac'
import type {
  Execucao,
  Indicador,
  Meta,
  Objetivo,
  PlanejamentoObjetivo,
} from '../types/api'

interface PreviewEvidencia {
  idExecucao: number
  url: string
  mime: string
  nome: string
}

interface FormLancamento {
  id_objetivo: string
  id_meta: string
  id_indicador: string
  percentual_de_andamento: string
}

const formVazio: FormLancamento = {
  id_objetivo: '',
  id_meta: '',
  id_indicador: '',
  percentual_de_andamento: '',
}

function nomeArquivo(path: string | null | undefined, fallback: string) {
  if (!path) return fallback
  const partes = path.replace(/\\/g, '/').split('/')
  return partes[partes.length - 1] || fallback
}

function ehImagem(mime: string, nome: string) {
  if (mime.startsWith('image/')) return true
  return /\.(png|jpe?g|webp|gif)$/i.test(nome)
}

function ehPdf(mime: string, nome: string) {
  if (mime.includes('pdf')) return true
  return /\.pdf$/i.test(nome)
}

export function ExecucoesPage() {
  const { user } = useAuth()
  const podeLancar = pode(user?.perfil, PERFIS_LANCAMENTO)
  const podePercentual = !!user?.pode_alterar_percentual
  const isAdmin = user?.perfil === 'Administrador'
  const [items, setItems] = useState<Execucao[]>([])
  const [objetivos, setObjetivos] = useState<Objetivo[]>([])
  const [metas, setMetas] = useState<Meta[]>([])
  const [indicadores, setIndicadores] = useState<Indicador[]>([])
  const [planejamentos, setPlanejamentos] = useState<PlanejamentoObjetivo[]>([])
  const [form, setForm] = useState<FormLancamento>(formVazio)
  const [anexo, setAnexo] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [preview, setPreview] = useState<PreviewEvidencia | null>(null)
  const [previewLoading, setPreviewLoading] = useState(false)
  const [previewError, setPreviewError] = useState<string | null>(null)
  const [editandoId, setEditandoId] = useState<number | null>(null)
  const [editPercentual, setEditPercentual] = useState('')
  const [salvandoPerc, setSalvandoPerc] = useState(false)
  const [adminEdit, setAdminEdit] = useState<Execucao | null>(null)
  const [adminForm, setAdminForm] = useState<FormLancamento>(formVazio)
  const [adminAnexo, setAdminAnexo] = useState<File | null>(null)
  const [adminSaving, setAdminSaving] = useState(false)
  const [adminError, setAdminError] = useState<string | null>(null)
  /** 0 = normal; 1 = 1ª confirmação; 2 = 2ª confirmação de exclusão. */
  const [deleteStep, setDeleteStep] = useState(0)
  const [deleting, setDeleting] = useState(false)
  const [filtroEixo, setFiltroEixo] = useState('')
  const [filtroUnidade, setFiltroUnidade] = useState('')
  const [filtroObjetivo, setFiltroObjetivo] = useState('')
  const [ordemPercentual, setOrdemPercentual] = useState<'' | 'asc' | 'desc'>('')

  const metasDoObjetivo = useMemo(() => {
    if (!form.id_objetivo) return []
    const id = Number(form.id_objetivo)
    return metas.filter((m) => m.id_objetivo === id)
  }, [form.id_objetivo, metas])

  const indicadoresDaMeta = useMemo(() => {
    if (!form.id_meta) return []
    const id = Number(form.id_meta)
    return indicadores.filter((i) => i.id_meta === id)
  }, [form.id_meta, indicadores])

  const planejamentoDoObjetivo = useMemo(() => {
    if (!form.id_objetivo) return null
    const id = Number(form.id_objetivo)
    return (
      planejamentos.find((p) => p.objetivos_estrategicos_id_objetivo === id) ?? null
    )
  }, [form.id_objetivo, planejamentos])

  const adminMetas = useMemo(() => {
    if (!adminForm.id_objetivo) return []
    const id = Number(adminForm.id_objetivo)
    return metas.filter((m) => m.id_objetivo === id)
  }, [adminForm.id_objetivo, metas])

  const adminIndicadores = useMemo(() => {
    if (!adminForm.id_meta) return []
    const id = Number(adminForm.id_meta)
    return indicadores.filter((i) => i.id_meta === id)
  }, [adminForm.id_meta, indicadores])

  const adminPlanejamento = useMemo(() => {
    if (!adminForm.id_objetivo) return null
    const id = Number(adminForm.id_objetivo)
    return (
      planejamentos.find((p) => p.objetivos_estrategicos_id_objetivo === id) ?? null
    )
  }, [adminForm.id_objetivo, planejamentos])

  const metaPorId = useMemo(() => {
    const map = new Map<number, Meta>()
    for (const m of metas) map.set(m.id_meta, m)
    return map
  }, [metas])

  const objetivoPorId = useMemo(() => {
    const map = new Map<number, Objetivo>()
    for (const o of objetivos) map.set(o.id_objetivo, o)
    return map
  }, [objetivos])

  const indicadorPorId = useMemo(() => {
    const map = new Map<number, Indicador>()
    for (const i of indicadores) map.set(i.id_indicador, i)
    return map
  }, [indicadores])

  const planejamentoPorId = useMemo(() => {
    const map = new Map<number, PlanejamentoObjetivo>()
    for (const p of planejamentos) map.set(p.id_planejamento_meta, p)
    return map
  }, [planejamentos])

  function rotulosExecucao(item: Execucao) {
    const meta = metaPorId.get(item.objetivo_metas_id_meta)
    const objetivo = meta ? objetivoPorId.get(meta.id_objetivo) : undefined
    const idIndicador = item.indicadores[0]?.indicadores_id_indicador
    const indicador = idIndicador != null ? indicadorPorId.get(idIndicador) : undefined
    const planejamento = planejamentoPorId.get(item.pessoa_meta_id_pessoa_meta)
    const idUnidade = planejamento?.id_unidade ?? null
    return {
      unidade:
        planejamento?.nome_unidade ||
        (idUnidade != null ? `#${idUnidade}` : '—'),
      eixo: objetivo?.macroprocesso || '—',
      objetivo: objetivo ? `${objetivo.codigo} — ${objetivo.descricao}` : '—',
      meta: meta ? `${meta.codigo} — ${meta.descricao}` : `#${item.objetivo_metas_id_meta}`,
      indicador: indicador
        ? indicador.descricao
        : idIndicador != null
          ? `#${idIndicador}`
          : '—',
    }
  }

  const linhas = useMemo(
    () => items.map((item) => ({ item, rotulos: rotulosExecucao(item) })),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [items, metaPorId, objetivoPorId, indicadorPorId, planejamentoPorId],
  )

  const opcoesEixo = useMemo(
    () => [...new Set(linhas.map((l) => l.rotulos.eixo))].sort((a, b) => a.localeCompare(b, 'pt-BR')),
    [linhas],
  )
  const opcoesUnidade = useMemo(
    () =>
      [...new Set(linhas.map((l) => l.rotulos.unidade))].sort((a, b) =>
        a.localeCompare(b, 'pt-BR'),
      ),
    [linhas],
  )
  const opcoesObjetivo = useMemo(
    () =>
      [...new Set(linhas.map((l) => l.rotulos.objetivo))].sort((a, b) =>
        a.localeCompare(b, 'pt-BR', { numeric: true }),
      ),
    [linhas],
  )

  const linhasVisiveis = useMemo(() => {
    const filtradas = linhas.filter(
      (l) =>
        (!filtroEixo || l.rotulos.eixo === filtroEixo) &&
        (!filtroUnidade || l.rotulos.unidade === filtroUnidade) &&
        (!filtroObjetivo || l.rotulos.objetivo === filtroObjetivo),
    )
    if (!ordemPercentual) return filtradas
    const sinal = ordemPercentual === 'asc' ? 1 : -1
    return [...filtradas].sort((a, b) => {
      const pa = a.item.percentual_de_andamento
      const pb = b.item.percentual_de_andamento
      if (pa == null && pb == null) return 0
      if (pa == null) return 1
      if (pb == null) return -1
      return (Number(pa) - Number(pb)) * sinal
    })
  }, [linhas, filtroEixo, filtroUnidade, filtroObjetivo, ordemPercentual])

  const filtrosAtivos = !!(filtroEixo || filtroUnidade || filtroObjetivo || ordemPercentual)

  function limparFiltros() {
    setFiltroEixo('')
    setFiltroUnidade('')
    setFiltroObjetivo('')
    setOrdemPercentual('')
  }

  async function carregar() {
    setLoading(true)
    setError(null)
    const falhas: string[] = []

    const tentar = async <T,>(rotulo: string, fn: () => Promise<T>, aplicar: (v: T) => void) => {
      try {
        aplicar(await fn())
      } catch (err) {
        falhas.push(`${rotulo}: ${mensagemErro(err)}`)
      }
    }

    await Promise.all([
      tentar('lançamentos', () => carregarTodasPaginas<Execucao>('/execucoes'), setItems),
      tentar('objetivos', () => carregarTodasPaginas<Objetivo>('/objetivos'), setObjetivos),
      tentar('metas', () => carregarTodasPaginas<Meta>('/metas'), setMetas),
      tentar(
        'indicadores',
        () => carregarTodasPaginas<Indicador>('/indicadores'),
        setIndicadores,
      ),
      tentar(
        'planejamentos',
        () => carregarTodasPaginas<PlanejamentoObjetivo>('/planejamentos/objetivos'),
        setPlanejamentos,
      ),
    ])

    if (falhas.length) setError(falhas.join(' · '))
    setLoading(false)
  }

  useEffect(() => {
    void carregar()
  }, [])

  useEffect(() => {
    return () => {
      if (preview?.url) URL.revokeObjectURL(preview.url)
    }
  }, [preview])

  function escolherObjetivo(id: string) {
    setForm({
      id_objetivo: id,
      id_meta: '',
      id_indicador: '',
      percentual_de_andamento: form.percentual_de_andamento,
    })
  }

  function escolherMeta(id: string) {
    setForm({ ...form, id_meta: id, id_indicador: '' })
  }

  function fecharPreview() {
    if (preview?.url) URL.revokeObjectURL(preview.url)
    setPreview(null)
    setPreviewError(null)
  }

  function abrirEdicaoAdmin(item: Execucao) {
    const meta = metaPorId.get(item.objetivo_metas_id_meta)
    const idIndicador = item.indicadores[0]?.indicadores_id_indicador
    setAdminEdit(item)
    setAdminForm({
      id_objetivo: meta ? String(meta.id_objetivo) : '',
      id_meta: String(item.objetivo_metas_id_meta),
      id_indicador: idIndicador != null ? String(idIndicador) : '',
      percentual_de_andamento:
        item.percentual_de_andamento != null ? String(item.percentual_de_andamento) : '0',
    })
    setAdminAnexo(null)
    setAdminError(null)
    setDeleteStep(0)
  }

  function fecharEdicaoAdmin() {
    setAdminEdit(null)
    setAdminForm(formVazio)
    setAdminAnexo(null)
    setAdminError(null)
    setDeleteStep(0)
    setDeleting(false)
  }

  async function confirmarExclusao() {
    if (!adminEdit) return
    setDeleting(true)
    setAdminError(null)
    try {
      await api.delete(`/execucoes/${adminEdit.meta_indicadorcol}`)
      setOk('Lançamento excluído.')
      fecharEdicaoAdmin()
      await carregar()
    } catch (err) {
      setAdminError(mensagemErro(err))
      setDeleteStep(0)
    } finally {
      setDeleting(false)
    }
  }

  async function salvarEdicaoAdmin(event: FormEvent) {
    event.preventDefault()
    if (!adminEdit) return
    if (!adminPlanejamento) {
      setAdminError('Este objetivo ainda não está em um planejamento.')
      return
    }
    setAdminSaving(true)
    setAdminError(null)
    const percentual = adminForm.percentual_de_andamento || '0'
    const indicadoresPayload = adminForm.id_indicador
      ? [
          {
            id_indicador: Number(adminForm.id_indicador),
            percentual_de_andamento: Number(percentual),
          },
        ]
      : []
    const body = new FormData()
    body.append('id_planejamento_meta', String(adminPlanejamento.id_planejamento_meta))
    body.append('id_meta', adminForm.id_meta)
    body.append('percentual_de_andamento', percentual)
    body.append('indicadores_json', JSON.stringify(indicadoresPayload))
    if (adminAnexo) body.append('anexo', adminAnexo)
    try {
      await api.patch(`/execucoes/${adminEdit.meta_indicadorcol}`, body)
      setOk('Lançamento atualizado.')
      fecharEdicaoAdmin()
      await carregar()
    } catch (err) {
      setAdminError(mensagemErro(err))
    } finally {
      setAdminSaving(false)
    }
  }

  async function abrirAnexo(item: Execucao) {
    setPreviewError(null)
    setPreviewLoading(true)
    if (preview?.url) URL.revokeObjectURL(preview.url)
    setPreview(null)
    try {
      const { data, headers } = await api.get<Blob>(
        `/execucoes/${item.meta_indicadorcol}/anexo`,
        { responseType: 'blob' },
      )
      const mime = String(headers['content-type'] || data.type || 'application/octet-stream')
      const nome = nomeArquivo(item.anexo_path, 'anexo')
      setPreview({
        idExecucao: item.meta_indicadorcol,
        url: URL.createObjectURL(data),
        mime,
        nome,
      })
    } catch (err) {
      setPreviewError(mensagemErro(err, 'Não foi possível abrir o arquivo.'))
      setPreview({
        idExecucao: item.meta_indicadorcol,
        url: '',
        mime: '',
        nome: 'anexo',
      })
    } finally {
      setPreviewLoading(false)
    }
  }

  async function salvarPercentual(idExecucao: number) {
    setSalvandoPerc(true)
    setError(null)
    try {
      await api.patch(`/execucoes/${idExecucao}/percentual`, {
        percentual_de_andamento: Number(editPercentual),
      })
      setOk('Percentual atualizado.')
      setEditandoId(null)
      setEditPercentual('')
      await carregar()
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setSalvandoPerc(false)
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setOk(null)

    if (!planejamentoDoObjetivo) {
      setError(
        'Este objetivo ainda não está em um planejamento. Inclua-o no planejamento antes de lançar.',
      )
      return
    }

    const percentual = podePercentual ? form.percentual_de_andamento || '0' : '0'
    const indicadoresPayload = form.id_indicador
      ? [
          {
            id_indicador: Number(form.id_indicador),
            percentual_de_andamento: Number(percentual),
          },
        ]
      : []

    const body = new FormData()
    body.append(
      'id_planejamento_meta',
      String(planejamentoDoObjetivo.id_planejamento_meta),
    )
    body.append('id_meta', form.id_meta)
    body.append('percentual_de_andamento', percentual)
    body.append('indicadores_json', JSON.stringify(indicadoresPayload))
    if (anexo) body.append('anexo', anexo)

    try {
      await api.post('/execucoes', body)
      setOk('Lançamento registrado.')
      setForm(formVazio)
      setAnexo(null)
      await carregar()
    } catch (err) {
      setError(mensagemErro(err))
    }
  }

  return (
    <div>
      <PageHeader
        title="Lançamentos"
        description="Escolha o objetivo, a meta e o indicador; anexe a evidência se houver."
      />
      {error ? (
        <div className="mb-4">
          <Alert>{error}</Alert>
        </div>
      ) : null}
      {ok ? (
        <div className="mb-4">
          <Alert tone="success">{ok}</Alert>
        </div>
      ) : null}

      {podeLancar ? (
        <form
          onSubmit={onSubmit}
          className="mb-6 grid gap-3 border border-ufj-line bg-white p-4 md:grid-cols-2"
        >
          <div>
            <Label htmlFor="obj">Objetivo</Label>
            <Select
              id="obj"
              value={form.id_objetivo}
              onChange={(e) => escolherObjetivo(e.target.value)}
              required
              disabled={loading || objetivos.length === 0}
            >
              <option value="">
                {loading
                  ? 'Carregando…'
                  : objetivos.length === 0
                    ? 'Nenhum objetivo disponível'
                    : 'Selecione'}
              </option>
              {objetivos.map((o) => (
                <option key={o.id_objetivo} value={o.id_objetivo}>
                  {o.codigo} — {o.descricao}
                </option>
              ))}
            </Select>
            {form.id_objetivo && !planejamentoDoObjetivo ? (
              <p className="mt-1 text-xs text-red-700">
                Sem planejamento vinculado a este objetivo.
              </p>
            ) : null}
          </div>

          <div>
            <Label htmlFor="meta">Meta</Label>
            <Select
              id="meta"
              value={form.id_meta}
              onChange={(e) => escolherMeta(e.target.value)}
              required
              disabled={!form.id_objetivo}
            >
              <option value="">
                {form.id_objetivo ? 'Selecione' : 'Escolha o objetivo primeiro'}
              </option>
              {metasDoObjetivo.map((m) => (
                <option key={m.id_meta} value={m.id_meta}>
                  {m.codigo} — {m.descricao}
                </option>
              ))}
            </Select>
          </div>

          <div>
            <Label htmlFor="ind">Indicador</Label>
            <Select
              id="ind"
              value={form.id_indicador}
              onChange={(e) => setForm({ ...form, id_indicador: e.target.value })}
              required
              disabled={!form.id_meta}
            >
              <option value="">
                {!form.id_meta
                  ? 'Escolha a meta primeiro'
                  : indicadoresDaMeta.length === 0
                    ? 'Nenhum indicador nesta meta'
                    : 'Selecione'}
              </option>
              {indicadoresDaMeta.map((ind) => (
                <option key={ind.id_indicador} value={ind.id_indicador}>
                  {ind.descricao}
                  {ind.periodicidade ? ` (${ind.periodicidade})` : ''}
                </option>
              ))}
            </Select>
          </div>

          <div>
            <Label htmlFor="perc">Percentual</Label>
            <Input
              id="perc"
              type="number"
              step="0.01"
              min={0}
              value={podePercentual ? form.percentual_de_andamento : ''}
              onChange={(e) =>
                setForm({ ...form, percentual_de_andamento: e.target.value })
              }
              required={podePercentual}
              disabled={!podePercentual}
              placeholder={podePercentual ? undefined : 'Somente PROPLAN / Administrador'}
            />
            {!podePercentual ? (
              <p className="mt-1 text-xs text-ufj-muted">
                Apenas Administrador ou usuários da PROPLAN com categoria Instituição ou Técnico
                podem informar o percentual.
              </p>
            ) : null}
          </div>

          <div>
            <Label htmlFor="anexo">Anexo</Label>
            <Input
              id="anexo"
              type="file"
              onChange={(e) => setAnexo(e.target.files?.[0] || null)}
            />
          </div>

          <div className="flex items-end">
            <Button type="submit">Lançar andamento</Button>
          </div>
        </form>
      ) : (
        <p className="mb-4 text-sm text-ufj-muted">Seu perfil só consulta os lançamentos.</p>
      )}

      {loading ? (
        <Spinner />
      ) : (
        <>
        <div className="mb-3 grid gap-3 border border-ufj-line bg-white p-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <Label htmlFor="f-eixo">Macroprocesso</Label>
            <Select
              id="f-eixo"
              value={filtroEixo}
              onChange={(e) => setFiltroEixo(e.target.value)}
            >
              <option value="">Todos</option>
              {opcoesEixo.map((o) => (
                <option key={o} value={o}>
                  {o}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label htmlFor="f-unidade">Unidade responsável</Label>
            <Select
              id="f-unidade"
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
          <div>
            <Label htmlFor="f-objetivo">Objetivo</Label>
            <Select
              id="f-objetivo"
              value={filtroObjetivo}
              onChange={(e) => setFiltroObjetivo(e.target.value)}
            >
              <option value="">Todos</option>
              {opcoesObjetivo.map((o) => (
                <option key={o} value={o}>
                  {o}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label htmlFor="f-ordem">Percentual</Label>
            <Select
              id="f-ordem"
              value={ordemPercentual}
              onChange={(e) => setOrdemPercentual(e.target.value as '' | 'asc' | 'desc')}
            >
              <option value="">Sem ordenação</option>
              <option value="asc">Crescente</option>
              <option value="desc">Decrescente</option>
            </Select>
          </div>
          <div className="flex items-center justify-between gap-3 sm:col-span-2 lg:col-span-4">
            <span className="text-xs text-ufj-muted">
              {linhasVisiveis.length} de {linhas.length} lançamento(s)
            </span>
            {filtrosAtivos ? (
              <Button type="button" variant="ghost" onClick={limparFiltros}>
                Limpar filtros
              </Button>
            ) : null}
          </div>
        </div>
        <div className="overflow-x-auto border border-ufj-line bg-white">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-ufj-blue-soft text-ufj-blue-dark">
              <tr>
                <th className="px-3 py-2">Eixo / macroprocesso</th>
                <th className="px-3 py-2">Unidade responsável</th>
                <th className="px-3 py-2">Objetivo</th>
                <th className="px-3 py-2">Meta</th>
                <th className="px-3 py-2">Indicador</th>
                <th className="px-3 py-2">Percentual</th>
                <th className="px-3 py-2">Anexo</th>
                <th className="px-3 py-2">Ações</th>
              </tr>
            </thead>
            <tbody>
              {linhasVisiveis.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-3 py-6 text-center text-ufj-muted">
                    Nenhum lançamento encontrado com os filtros atuais.
                  </td>
                </tr>
              ) : null}
              {linhasVisiveis.map(({ item, rotulos }) => {
                return (
                  <tr key={item.meta_indicadorcol} className="border-t border-ufj-line align-top">
                    <td className="px-3 py-2 max-w-[10rem]">{rotulos.eixo}</td>
                    <td className="px-3 py-2 max-w-[10rem]">{rotulos.unidade}</td>
                    <td className="px-3 py-2 max-w-[12rem]">{rotulos.objetivo}</td>
                    <td className="px-3 py-2 max-w-[12rem]">{rotulos.meta}</td>
                    <td className="px-3 py-2 max-w-[14rem]">{rotulos.indicador}</td>
                    <td className="px-3 py-2">
                      {editandoId === item.meta_indicadorcol && !isAdmin ? (
                        <div className="flex flex-wrap items-center gap-2">
                          <Input
                            type="number"
                            step="0.01"
                            min={0}
                            className="w-24"
                            value={editPercentual}
                            onChange={(e) => setEditPercentual(e.target.value)}
                            disabled={salvandoPerc}
                          />
                          <Button
                            type="button"
                            onClick={() => void salvarPercentual(item.meta_indicadorcol)}
                            disabled={salvandoPerc}
                          >
                            Salvar
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            onClick={() => {
                              setEditandoId(null)
                              setEditPercentual('')
                            }}
                            disabled={salvandoPerc}
                          >
                            Cancelar
                          </Button>
                        </div>
                      ) : (
                        <div className="flex flex-wrap items-center gap-2">
                          <span>
                            {item.percentual_de_andamento != null
                              ? `${Number(item.percentual_de_andamento).toFixed(1)}%`
                              : '—'}
                          </span>
                          {podePercentual && !isAdmin ? (
                            <Button
                              type="button"
                              variant="ghost"
                              onClick={() => {
                                setEditandoId(item.meta_indicadorcol)
                                setEditPercentual(
                                  item.percentual_de_andamento != null
                                    ? String(item.percentual_de_andamento)
                                    : '0',
                                )
                              }}
                            >
                              Editar %
                            </Button>
                          ) : null}
                        </div>
                      )}
                    </td>
                    <td className="px-3 py-2">
                      {item.anexo_path ? (
                        <Button
                          type="button"
                          variant="secondary"
                          onClick={() => void abrirAnexo(item)}
                        >
                          Ver anexo
                        </Button>
                      ) : (
                        <span className="text-ufj-muted">—</span>
                      )}
                    </td>
                    <td className="px-3 py-2">
                      {isAdmin ? (
                        <Button
                          type="button"
                          variant="secondary"
                          onClick={() => abrirEdicaoAdmin(item)}
                        >
                          Editar
                        </Button>
                      ) : (
                        <span className="text-ufj-muted">—</span>
                      )}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        </>
      )}

      <Modal
        open={!!adminEdit}
        title={
          adminEdit
            ? `Editar lançamento #${adminEdit.meta_indicadorcol}`
            : 'Editar lançamento'
        }
        onClose={fecharEdicaoAdmin}
        wide
      >
        {adminEdit ? (
          <form onSubmit={salvarEdicaoAdmin} className="grid gap-3 md:grid-cols-2">
            {adminError ? (
              <div className="md:col-span-2">
                <Alert>{adminError}</Alert>
              </div>
            ) : null}
            <div>
              <Label htmlFor="adm-obj">Objetivo</Label>
              <Select
                id="adm-obj"
                value={adminForm.id_objetivo}
                onChange={(e) =>
                  setAdminForm({
                    id_objetivo: e.target.value,
                    id_meta: '',
                    id_indicador: '',
                    percentual_de_andamento: adminForm.percentual_de_andamento,
                  })
                }
                required
              >
                <option value="">Selecione</option>
                {objetivos.map((o) => (
                  <option key={o.id_objetivo} value={o.id_objetivo}>
                    {o.codigo} — {o.descricao}
                  </option>
                ))}
              </Select>
              {adminForm.id_objetivo && !adminPlanejamento ? (
                <p className="mt-1 text-xs text-red-700">
                  Sem planejamento vinculado a este objetivo.
                </p>
              ) : null}
            </div>
            <div>
              <Label htmlFor="adm-meta">Meta</Label>
              <Select
                id="adm-meta"
                value={adminForm.id_meta}
                onChange={(e) =>
                  setAdminForm({
                    ...adminForm,
                    id_meta: e.target.value,
                    id_indicador: '',
                  })
                }
                required
                disabled={!adminForm.id_objetivo}
              >
                <option value="">Selecione</option>
                {adminMetas.map((m) => (
                  <option key={m.id_meta} value={m.id_meta}>
                    {m.codigo} — {m.descricao}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label htmlFor="adm-ind">Indicador</Label>
              <Select
                id="adm-ind"
                value={adminForm.id_indicador}
                onChange={(e) =>
                  setAdminForm({ ...adminForm, id_indicador: e.target.value })
                }
                required
                disabled={!adminForm.id_meta}
              >
                <option value="">Selecione</option>
                {adminIndicadores.map((ind) => (
                  <option key={ind.id_indicador} value={ind.id_indicador}>
                    {ind.descricao}
                    {ind.periodicidade ? ` (${ind.periodicidade})` : ''}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label htmlFor="adm-perc">Percentual</Label>
              <Input
                id="adm-perc"
                type="number"
                step="0.01"
                min={0}
                value={adminForm.percentual_de_andamento}
                onChange={(e) =>
                  setAdminForm({
                    ...adminForm,
                    percentual_de_andamento: e.target.value,
                  })
                }
                required
              />
            </div>
            <div className="md:col-span-2">
              <Label htmlFor="adm-anexo">Anexo</Label>
              <Input
                id="adm-anexo"
                type="file"
                onChange={(e) => setAdminAnexo(e.target.files?.[0] || null)}
              />
              {adminEdit.anexo_path && !adminAnexo ? (
                <p className="mt-1 text-xs text-ufj-muted">
                  Anexo atual mantido se nenhum arquivo novo for enviado.
                </p>
              ) : null}
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-ufj-line pt-3 md:col-span-2">
              <div className="flex flex-wrap items-center gap-2">
                {deleteStep === 0 ? (
                  <Button
                    type="button"
                    variant="danger"
                    disabled={adminSaving || deleting}
                    onClick={() => setDeleteStep(1)}
                  >
                    Excluir lançamento
                  </Button>
                ) : null}
                {deleteStep === 1 ? (
                  <>
                    <p className="text-sm text-ufj-muted">Excluir este lançamento?</p>
                    <Button
                      type="button"
                      variant="danger"
                      disabled={deleting}
                      onClick={() => setDeleteStep(2)}
                    >
                      Sim, continuar
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      disabled={deleting}
                      onClick={() => setDeleteStep(0)}
                    >
                      Não
                    </Button>
                  </>
                ) : null}
                {deleteStep === 2 ? (
                  <>
                    <p className="text-sm text-red-800">
                      Última confirmação: a exclusão é permanente.
                    </p>
                    <Button
                      type="button"
                      variant="danger"
                      disabled={deleting}
                      onClick={() => void confirmarExclusao()}
                    >
                      {deleting ? 'Excluindo…' : 'Confirmar exclusão'}
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      disabled={deleting}
                      onClick={() => setDeleteStep(0)}
                    >
                      Cancelar exclusão
                    </Button>
                  </>
                ) : null}
              </div>
              <div className="flex flex-wrap gap-2">
                <Button type="button" variant="ghost" onClick={fecharEdicaoAdmin} disabled={deleting}>
                  Cancelar
                </Button>
                <Button type="submit" disabled={adminSaving || deleting || deleteStep > 0}>
                  {adminSaving ? 'Salvando…' : 'Salvar alterações'}
                </Button>
              </div>
            </div>
          </form>
        ) : null}
      </Modal>

      <Modal
        open={previewLoading || !!preview}
        title={
          previewLoading
            ? 'Carregando anexo…'
            : preview
              ? `Anexo · lançamento #${preview.idExecucao}`
              : 'Anexo'
        }
        onClose={fecharPreview}
        wide
      >
        {previewLoading ? (
          <Spinner label="Baixando arquivo…" />
        ) : previewError ? (
          <Alert>{previewError}</Alert>
        ) : preview?.url ? (
          <div className="space-y-3">
            <p className="text-sm text-ufj-muted">{preview.nome}</p>
            {ehImagem(preview.mime, preview.nome) ? (
              <img
                src={preview.url}
                alt={preview.nome}
                className="max-h-[70vh] w-full object-contain"
              />
            ) : ehPdf(preview.mime, preview.nome) ? (
              <iframe
                title={preview.nome}
                src={preview.url}
                className="h-[70vh] w-full border border-ufj-line"
              />
            ) : (
              <div className="space-y-3 border border-ufj-line bg-ufj-surface p-4 text-sm">
                <p>Pré-visualização não disponível para este tipo de arquivo.</p>
                <a
                  href={preview.url}
                  download={preview.nome}
                  className="inline-flex rounded bg-ufj-blue px-3 py-2 font-semibold text-white hover:bg-ufj-blue-dark"
                >
                  Baixar arquivo
                </a>
              </div>
            )}
            {(ehImagem(preview.mime, preview.nome) || ehPdf(preview.mime, preview.nome)) && (
              <a
                href={preview.url}
                download={preview.nome}
                className="inline-flex text-sm font-semibold text-ufj-blue hover:underline"
              >
                Baixar
              </a>
            )}
          </div>
        ) : null}
      </Modal>
    </div>
  )
}

import { useEffect, useMemo, useState, type FormEvent } from 'react'
import { Alert } from '../components/ui/Alert'
import { Button, Input, Label, Select, Textarea } from '../components/ui/Field'
import { Modal } from '../components/ui/Modal'
import { PageHeader } from '../components/ui/PageHeader'
import { Spinner } from '../components/ui/Spinner'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import { mensagemErro } from '../lib/errors'
import { PERFIS_CATALOGO, PERFIS_PLANEJAMENTO, pode } from '../lib/rbac'
import type {
  Indicador,
  Meta,
  Objetivo,
  Page,
  Pdi,
  PlanejamentoObjetivoResumo,
  Unidade,
} from '../types/api'

type Editor =
  | { tipo: 'objetivo'; id?: number }
  | { tipo: 'meta'; idObjetivo: number; id?: number }
  | { tipo: 'indicador'; idMeta: number; id?: number }
  | null

const emptyObjetivo = { codigo: '', descricao: '', macroprocesso: '' }
const emptyMeta = { codigo: '', descricao: '', prazo_sugerido: '' }
const emptyIndicador = { descricao: '', forma_calculo: '', periodicidade: '' }

function fmtPct(valor: string | number | null | undefined) {
  if (valor === null || valor === undefined || valor === '') return '—'
  const n = Number(valor)
  if (Number.isNaN(n)) return '—'
  return `${n.toFixed(1)}%`
}

function fmtDataHora(iso: string | null | undefined) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleString('pt-BR')
}

function alertaManual(params: {
  porNome?: string | null
  em?: string | null
  automatico?: string | number | null
}) {
  const quem = params.porNome || 'usuário'
  return `Percentual alterado manualmente por ${quem} em ${fmtDataHora(params.em)}. O valor automático seria ${fmtPct(params.automatico)}.`
}

export function ObjetivosPage() {
  const { user } = useAuth()
  const podeEscrever = pode(user?.perfil, PERFIS_CATALOGO)
  const podePlanejar = pode(user?.perfil, PERFIS_PLANEJAMENTO)
  const unidadeFixa = user?.perfil === 'Gestor de Unidade' || !podePlanejar
  const camposPlanSomenteLeitura = !podePlanejar

  const [pdis, setPdis] = useState<Pdi[]>([])
  const [idPdi, setIdPdi] = useState<number | null>(null)
  const [objetivos, setObjetivos] = useState<Objetivo[]>([])
  const [metas, setMetas] = useState<Meta[]>([])
  const [indicadores, setIndicadores] = useState<Indicador[]>([])
  const [unidades, setUnidades] = useState<Unidade[]>([])
  const [abertosObj, setAbertosObj] = useState<Set<number>>(new Set())
  const [abertosMeta, setAbertosMeta] = useState<Set<number>>(new Set())
  const [editor, setEditor] = useState<Editor>(null)
  const [formObj, setFormObj] = useState(emptyObjetivo)
  const [formMeta, setFormMeta] = useState(emptyMeta)
  const [formInd, setFormInd] = useState(emptyIndicador)
  const [planObjetivo, setPlanObjetivo] = useState<Objetivo | null>(null)
  const [planResumo, setPlanResumo] = useState<PlanejamentoObjetivoResumo | null>(null)
  const [unidadesParaVincular, setUnidadesParaVincular] = useState<number[]>([])
  const [prazoNovo, setPrazoNovo] = useState(String(new Date().getFullYear()))
  const [planLoading, setPlanLoading] = useState(false)
  const [metaPct, setMetaPct] = useState<Meta | null>(null)
  const [formMetaPct, setFormMetaPct] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)

  const metasPorObjetivo = useMemo(() => {
    const map = new Map<number, Meta[]>()
    for (const meta of metas) {
      const lista = map.get(meta.id_objetivo) ?? []
      lista.push(meta)
      map.set(meta.id_objetivo, lista)
    }
    return map
  }, [metas])

  const indicadoresPorMeta = useMemo(() => {
    const map = new Map<number, Indicador[]>()
    for (const ind of indicadores) {
      const lista = map.get(ind.id_meta) ?? []
      lista.push(ind)
      map.set(ind.id_meta, lista)
    }
    return map
  }, [indicadores])

  async function carregar(idPdiFiltro: number) {
    setLoading(true)
    setError(null)
    try {
      const params = { limit: 200, id_pdi: idPdiFiltro }
      const [o, m, i] = await Promise.all([
        api.get<Page<Objetivo>>('/objetivos', { params }),
        api.get<Page<Meta>>('/metas', { params }),
        api.get<Page<Indicador>>('/indicadores', { params }),
      ])
      setObjetivos(o.data.items)
      setMetas(m.data.items)
      setIndicadores(i.data.items)
      setAbertosObj(new Set())
      setAbertosMeta(new Set())
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void api
      .get<Pdi[]>('/pdis')
      .then((res) => {
        setPdis(res.data)
        const preferido =
          res.data.find((p) => p.ano_inicio === 2024 && p.ano_fim === 2027) ?? res.data[0] ?? null
        setIdPdi(preferido?.id_pdi ?? null)
      })
      .catch((err) => setError(mensagemErro(err)))
    void api
      .get<Unidade[]>('/unidades')
      .then((res) => setUnidades(res.data))
      .catch(() => setUnidades([]))
  }, [])

  useEffect(() => {
    if (idPdi == null) return
    void carregar(idPdi)
  }, [idPdi])

  async function recarregar() {
    if (idPdi == null) return
    await carregar(idPdi)
  }

  async function carregarResumoPlanejamento(idObjetivo: number) {
    setPlanLoading(true)
    try {
      const { data } = await api.get<PlanejamentoObjetivoResumo>(
        `/planejamentos/objetivos/resumo/${idObjetivo}`,
      )
      setPlanResumo(data)
      setUnidadesParaVincular([])
      setPrazoNovo(String(new Date().getFullYear()))
    } catch (err) {
      setPlanResumo(null)
      setError(mensagemErro(err))
    } finally {
      setPlanLoading(false)
    }
  }

  async function abrirPlanejamento(objetivo: Objetivo) {
    setPlanObjetivo(objetivo)
    setPlanResumo(null)
    setUnidadesParaVincular([])
    setOk(null)
    setError(null)
    await carregarResumoPlanejamento(objetivo.id_objetivo)
  }

  function fecharPlanejamento() {
    setPlanObjetivo(null)
    setPlanResumo(null)
    setUnidadesParaVincular([])
  }

  async function vincularUnidadesSelecionadas() {
    if (!planObjetivo || !podePlanejar) return
    const ids = unidadeFixa
      ? user?.id_unidade
        ? [user.id_unidade]
        : []
      : unidadesParaVincular
    if (ids.length === 0) {
      setError('Selecione ao menos uma unidade para vincular.')
      return
    }
    setSaving(true)
    setError(null)
    try {
      const media = Number(planResumo?.percentual_automatico ?? 0)
      const { data } = await api.put<PlanejamentoObjetivoResumo>(
        '/planejamentos/objetivos/salvar-lote',
        {
          objetivos_estrategicos_id_objetivo: planObjetivo.id_objetivo,
          itens: ids.map((id_unidade) => ({
            id_unidade,
            prazo_final: Number(prazoNovo),
            percentual_andamento: media,
            consecucao: media >= 100 ? 'Concluída' : 'Não concluída',
          })),
        },
      )
      setPlanResumo(data)
      setUnidadesParaVincular([])
      setOk(`${ids.length} unidade(s) vinculada(s) ao objetivo.`)
      await recarregar()
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setSaving(false)
    }
  }

  function toggleUnidadeParaVincular(id: number) {
    setUnidadesParaVincular((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    )
  }

  const idsUnidadesVinculadas = useMemo(() => {
    const set = new Set<number>()
    for (const item of planResumo?.itens ?? []) {
      if (item.id_unidade != null) set.add(item.id_unidade)
    }
    return set
  }, [planResumo])

  const unidadesDisponiveisParaVincular = useMemo(() => {
    if (unidadeFixa) {
      return unidades.filter((u) => u.id_unidade === user?.id_unidade)
    }
    return unidades.filter((u) => !idsUnidadesVinculadas.has(u.id_unidade))
  }, [unidades, idsUnidadesVinculadas, unidadeFixa, user?.id_unidade])

  function abrirMetaPct(meta: Meta) {
    setMetaPct(meta)
    setFormMetaPct(
      meta.percentual_manual &&
      meta.percentual_andamento !== null &&
      meta.percentual_andamento !== undefined
        ? String(meta.percentual_andamento)
        : String(meta.percentual_automatico ?? meta.percentual_andamento ?? '0'),
    )
    setOk(null)
    setError(null)
  }

  function fecharMetaPct() {
    setMetaPct(null)
    setFormMetaPct('')
  }

  async function salvarMetaPct(event: FormEvent) {
    event.preventDefault()
    if (!metaPct || !podePlanejar) return
    setSaving(true)
    setError(null)
    try {
      await api.put<Meta>(`/metas/${metaPct.id_meta}/percentual`, {
        percentual_andamento: Number(formMetaPct),
      })
      setOk(`Percentual da meta ${metaPct.codigo} atualizado.`)
      fecharMetaPct()
      await recarregar()
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setSaving(false)
    }
  }

  async function recalcularMeta(meta: Meta) {
    if (!podePlanejar) return
    setSaving(true)
    setError(null)
    try {
      await api.post<Meta>(`/metas/${meta.id_meta}/recalcular`)
      setOk(`Percentual da meta ${meta.codigo} recalculado automaticamente.`)
      await recarregar()
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setSaving(false)
    }
  }

  function toggleObj(id: number) {
    setAbertosObj((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  function toggleMeta(id: number) {
    setAbertosMeta((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  function abrirNovoObjetivo() {
    if (idPdi == null) {
      setError('Selecione um ciclo de PDI antes de criar objetivo.')
      return
    }
    setFormObj(emptyObjetivo)
    setEditor({ tipo: 'objetivo' })
    setOk(null)
    setError(null)
  }

  function abrirEditarObjetivo(item: Objetivo) {
    setFormObj({
      codigo: item.codigo,
      descricao: item.descricao,
      macroprocesso: item.macroprocesso,
    })
    setEditor({ tipo: 'objetivo', id: item.id_objetivo })
    setOk(null)
    setError(null)
  }

  function abrirNovaMeta(idObjetivo: number) {
    setFormMeta(emptyMeta)
    setEditor({ tipo: 'meta', idObjetivo })
    setAbertosObj((prev) => new Set(prev).add(idObjetivo))
    setOk(null)
    setError(null)
  }

  function abrirEditarMeta(item: Meta) {
    setFormMeta({
      codigo: item.codigo,
      descricao: item.descricao,
      prazo_sugerido: item.prazo_sugerido || '',
    })
    setEditor({ tipo: 'meta', idObjetivo: item.id_objetivo, id: item.id_meta })
    setAbertosObj((prev) => new Set(prev).add(item.id_objetivo))
    setOk(null)
    setError(null)
  }

  function abrirNovoIndicador(idMeta: number, idObjetivo: number) {
    setFormInd(emptyIndicador)
    setEditor({ tipo: 'indicador', idMeta })
    setAbertosObj((prev) => new Set(prev).add(idObjetivo))
    setAbertosMeta((prev) => new Set(prev).add(idMeta))
    setOk(null)
    setError(null)
  }

  function abrirEditarIndicador(item: Indicador, idObjetivo: number) {
    setFormInd({
      descricao: item.descricao,
      forma_calculo: item.forma_calculo || '',
      periodicidade: item.periodicidade || '',
    })
    setEditor({ tipo: 'indicador', idMeta: item.id_meta, id: item.id_indicador })
    setAbertosObj((prev) => new Set(prev).add(idObjetivo))
    setAbertosMeta((prev) => new Set(prev).add(item.id_meta))
    setOk(null)
    setError(null)
  }

  async function salvar(event: FormEvent) {
    event.preventDefault()
    if (!editor) return
    setSaving(true)
    setError(null)
    setOk(null)
    try {
      if (editor.tipo === 'objetivo') {
        if (idPdi == null) {
          setError('Selecione um ciclo de PDI.')
          setSaving(false)
          return
        }
        const payload = { ...formObj, id_pdi: idPdi }
        if (editor.id) {
          await api.patch(`/objetivos/${editor.id}`, payload)
          setOk('Objetivo atualizado.')
        } else {
          await api.post('/objetivos', payload)
          setOk('Objetivo criado.')
        }
      } else if (editor.tipo === 'meta') {
        const payload = {
          id_objetivo: editor.idObjetivo,
          codigo: formMeta.codigo,
          descricao: formMeta.descricao,
          prazo_sugerido: formMeta.prazo_sugerido || null,
        }
        if (editor.id) {
          await api.patch(`/metas/${editor.id}`, payload)
          setOk('Meta atualizada.')
        } else {
          await api.post('/metas', payload)
          setOk('Meta criada.')
        }
      } else {
        const payload = {
          id_meta: editor.idMeta,
          descricao: formInd.descricao,
          forma_calculo: formInd.forma_calculo || null,
          periodicidade: formInd.periodicidade || null,
        }
        if (editor.id) {
          await api.patch(`/indicadores/${editor.id}`, payload)
          setOk('Indicador atualizado.')
        } else {
          await api.post('/indicadores', payload)
          setOk('Indicador criado.')
        }
      }
      setEditor(null)
      await recarregar()
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setSaving(false)
    }
  }

  async function excluirObjetivo(id: number) {
    if (!confirm('Excluir este objetivo?')) return
    try {
      await api.delete(`/objetivos/${id}`)
      setOk('Objetivo excluído.')
      await recarregar()
    } catch (err) {
      setError(mensagemErro(err))
    }
  }

  async function excluirMeta(id: number) {
    if (!confirm('Excluir esta meta?')) return
    try {
      await api.delete(`/metas/${id}`)
      setOk('Meta excluída.')
      await recarregar()
    } catch (err) {
      setError(mensagemErro(err))
    }
  }

  async function excluirIndicador(id: number) {
    if (!confirm('Excluir este indicador?')) return
    try {
      await api.delete(`/indicadores/${id}`)
      setOk('Indicador excluído.')
      await recarregar()
    } catch (err) {
      setError(mensagemErro(err))
    }
  }

  const tituloEditor =
    editor?.tipo === 'objetivo'
      ? editor.id
        ? 'Editar objetivo'
        : 'Novo objetivo'
      : editor?.tipo === 'meta'
        ? editor.id
          ? 'Editar meta'
          : 'Nova meta'
        : editor?.tipo === 'indicador'
          ? editor.id
            ? 'Editar indicador'
            : 'Novo indicador'
          : ''

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-end gap-3">
        <div className="min-w-[220px]">
          <Label htmlFor="filtro-pdi">Ciclo de PDI</Label>
          <Select
            id="filtro-pdi"
            value={idPdi ?? ''}
            onChange={(e) => setIdPdi(e.target.value ? Number(e.target.value) : null)}
            disabled={pdis.length === 0}
          >
            {pdis.length === 0 ? <option value="">Nenhum PDI cadastrado</option> : null}
            {pdis.map((p) => (
              <option key={p.id_pdi} value={p.id_pdi}>
                {p.nome || `PDI ${p.ano_inicio}-${p.ano_fim}`}
              </option>
            ))}
          </Select>
        </div>
      </div>

      <PageHeader
        title="Objetivos"
        description="Clique no objetivo para ver as metas; clique na meta para ver os indicadores."
        actions={
          podeEscrever ? (
            <Button type="button" onClick={abrirNovoObjetivo} disabled={idPdi == null}>
              Novo objetivo
            </Button>
          ) : undefined
        }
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

      <Modal
        open={!!planObjetivo}
        wide
        title={
          planObjetivo
            ? `${camposPlanSomenteLeitura ? 'Consultar' : 'Planejamento'} — ${planObjetivo.codigo}`
            : 'Planejamento'
        }
        onClose={fecharPlanejamento}
      >
        {planObjetivo ? (
          <div className="space-y-4">
            {planLoading ? <Spinner /> : null}

            <div className="rounded border border-ufj-line bg-ufj-surface/50 px-3 py-2">
              <p className="text-xs font-semibold uppercase tracking-wide text-ufj-muted">
                Média automática do objetivo
              </p>
              <p className="mt-1 text-lg font-semibold text-ufj-blue-dark">
                {fmtPct(planResumo?.percentual_automatico)}
              </p>
              <p className="mt-1 text-xs text-ufj-muted">
                Média das metas (cada meta = média do % mais recente dos indicadores). Independente
                da unidade selecionada.
              </p>
            </div>

            {!planLoading && (planResumo?.itens.length ?? 0) === 0 ? (
              <Alert tone="info">
                Nenhuma unidade vinculada a este objetivo ainda.
                {podePlanejar ? ' Selecione abaixo para criar o planejamento por unidade.' : ''}
              </Alert>
            ) : null}

            <div className="space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wide text-ufj-muted">
                Unidades vinculadas
              </p>
              {(planResumo?.itens ?? []).map((item) => {
                const nome =
                  item.nome_unidade ||
                  unidades.find((u) => u.id_unidade === item.id_unidade)?.nome ||
                  `#${item.id_unidade}`
                return (
                  <div
                    key={item.id_planejamento_meta}
                    className="border border-ufj-line bg-white px-3 py-2"
                  >
                    <p className="text-sm font-semibold text-ufj-ink">{nome}</p>
                  </div>
                )
              })}
            </div>

            {podePlanejar ? (
              <div className="space-y-3 border-t border-ufj-line pt-3">
                <p className="text-xs font-semibold uppercase tracking-wide text-ufj-muted">
                  {unidadeFixa ? 'Vincular minha unidade' : 'Vincular unidades'}
                </p>
                {unidadeFixa ? (
                  idsUnidadesVinculadas.has(user?.id_unidade ?? -1) ? (
                    <p className="text-sm text-ufj-muted">Sua unidade já está vinculada.</p>
                  ) : (
                    <div className="flex flex-wrap items-end gap-2">
                      <div>
                        <Label htmlFor="prazo-novo-gestor">Prazo final (ano)</Label>
                        <Input
                          id="prazo-novo-gestor"
                          type="number"
                          min={1901}
                          max={2155}
                          value={prazoNovo}
                          onChange={(e) => setPrazoNovo(e.target.value)}
                          disabled={saving}
                        />
                      </div>
                      <Button
                        type="button"
                        onClick={() => void vincularUnidadesSelecionadas()}
                        disabled={saving}
                      >
                        Vincular minha unidade
                      </Button>
                    </div>
                  )
                ) : unidadesDisponiveisParaVincular.length === 0 ? (
                  <p className="text-sm text-ufj-muted">
                    Todas as unidades cadastradas já estão vinculadas a este objetivo.
                  </p>
                ) : (
                  <>
                    <div className="max-h-40 space-y-1 overflow-y-auto rounded border border-ufj-line p-2">
                      {unidadesDisponiveisParaVincular.map((u) => (
                        <label
                          key={u.id_unidade}
                          className="flex cursor-pointer items-center gap-2 text-sm text-ufj-ink"
                        >
                          <input
                            type="checkbox"
                            checked={unidadesParaVincular.includes(u.id_unidade)}
                            onChange={() => toggleUnidadeParaVincular(u.id_unidade)}
                            disabled={saving}
                          />
                          {u.nome}
                        </label>
                      ))}
                    </div>
                    <div className="flex flex-wrap items-end gap-2">
                      <div>
                        <Label htmlFor="prazo-novo">Prazo final (ano)</Label>
                        <Input
                          id="prazo-novo"
                          type="number"
                          min={1901}
                          max={2155}
                          value={prazoNovo}
                          onChange={(e) => setPrazoNovo(e.target.value)}
                          disabled={saving}
                        />
                      </div>
                      <Button
                        type="button"
                        onClick={() => void vincularUnidadesSelecionadas()}
                        disabled={saving || unidadesParaVincular.length === 0}
                      >
                        Vincular selecionadas ({unidadesParaVincular.length})
                      </Button>
                    </div>
                    <p className="text-xs text-ufj-muted">
                      O % inicial de cada unidade usa a média automática do objetivo (
                      {fmtPct(planResumo?.percentual_automatico)}).
                    </p>
                  </>
                )}
              </div>
            ) : null}

            <div className="flex justify-end border-t border-ufj-line pt-3">
              <Button type="button" variant="ghost" onClick={fecharPlanejamento}>
                Fechar
              </Button>
            </div>
          </div>
        ) : null}
      </Modal>

      <Modal
        open={!!metaPct}
        title={metaPct ? `Percentual da meta — ${metaPct.codigo}` : 'Percentual da meta'}
        onClose={fecharMetaPct}
      >
        {metaPct ? (
          <form onSubmit={salvarMetaPct} className="space-y-3">
            {metaPct.percentual_manual ? (
              <Alert tone="info">
                {alertaManual({
                  porNome: metaPct.percentual_manual_por_nome,
                  em: metaPct.percentual_manual_em,
                  automatico: metaPct.percentual_automatico,
                })}
              </Alert>
            ) : null}
            <p className="text-sm text-ufj-muted">
              Média automática dos indicadores:{' '}
              <span className="font-semibold text-ufj-ink">
                {fmtPct(metaPct.percentual_automatico)}
              </span>
            </p>
            <div>
              <Label htmlFor="meta-pct">Percentual</Label>
              <Input
                id="meta-pct"
                type="number"
                min={0}
                max={999.99}
                step={0.01}
                value={formMetaPct}
                onChange={(e) => setFormMetaPct(e.target.value)}
                required
                disabled={saving}
              />
            </div>
            <div className="flex flex-wrap justify-end gap-2 border-t border-ufj-line pt-3">
              {metaPct.percentual_manual ? (
                <Button
                  type="button"
                  variant="secondary"
                  disabled={saving}
                  onClick={() => {
                    void recalcularMeta(metaPct).then(() => fecharMetaPct())
                  }}
                >
                  Recalcular automático
                </Button>
              ) : null}
              <Button type="button" variant="ghost" onClick={fecharMetaPct} disabled={saving}>
                Cancelar
              </Button>
              <Button type="submit" disabled={saving}>
                {saving ? 'Salvando…' : 'Salvar'}
              </Button>
            </div>
          </form>
        ) : null}
      </Modal>

      <Modal open={!!editor} title={tituloEditor} onClose={() => setEditor(null)}>
        {editor ? (
          <form onSubmit={salvar} className="space-y-3">
            {editor.tipo === 'objetivo' ? (
              <div className="grid gap-3 md:grid-cols-2">
                <div>
                  <Label htmlFor="obj-codigo">Código</Label>
                  <Input
                    id="obj-codigo"
                    value={formObj.codigo}
                    onChange={(e) => setFormObj({ ...formObj, codigo: e.target.value })}
                    required
                    maxLength={10}
                  />
                </div>
                <div>
                  <Label htmlFor="obj-macro">Macroprocesso</Label>
                  <Input
                    id="obj-macro"
                    value={formObj.macroprocesso}
                    onChange={(e) => setFormObj({ ...formObj, macroprocesso: e.target.value })}
                    required
                  />
                </div>
                <div className="md:col-span-2">
                  <Label htmlFor="obj-desc">Descrição</Label>
                  <Textarea
                    id="obj-desc"
                    value={formObj.descricao}
                    onChange={(e) => setFormObj({ ...formObj, descricao: e.target.value })}
                    required
                  />
                </div>
              </div>
            ) : null}

            {editor.tipo === 'meta' ? (
              <div className="grid gap-3 md:grid-cols-2">
                <div>
                  <Label htmlFor="meta-codigo">Código</Label>
                  <Input
                    id="meta-codigo"
                    value={formMeta.codigo}
                    onChange={(e) => setFormMeta({ ...formMeta, codigo: e.target.value })}
                    required
                  />
                </div>
                <div>
                  <Label htmlFor="meta-prazo">Prazo sugerido</Label>
                  <Input
                    id="meta-prazo"
                    value={formMeta.prazo_sugerido}
                    onChange={(e) => setFormMeta({ ...formMeta, prazo_sugerido: e.target.value })}
                  />
                </div>
                <div className="md:col-span-2">
                  <Label htmlFor="meta-desc">Descrição</Label>
                  <Textarea
                    id="meta-desc"
                    value={formMeta.descricao}
                    onChange={(e) => setFormMeta({ ...formMeta, descricao: e.target.value })}
                    required
                  />
                </div>
              </div>
            ) : null}

            {editor.tipo === 'indicador' ? (
              <div className="grid gap-3 md:grid-cols-2">
                <div>
                  <Label htmlFor="ind-per">Periodicidade</Label>
                  <Input
                    id="ind-per"
                    value={formInd.periodicidade}
                    onChange={(e) => setFormInd({ ...formInd, periodicidade: e.target.value })}
                  />
                </div>
                <div className="md:col-span-2">
                  <Label htmlFor="ind-desc">Descrição</Label>
                  <Textarea
                    id="ind-desc"
                    value={formInd.descricao}
                    onChange={(e) => setFormInd({ ...formInd, descricao: e.target.value })}
                    required
                  />
                </div>
                <div className="md:col-span-2">
                  <Label htmlFor="ind-calc">Forma de cálculo</Label>
                  <Textarea
                    id="ind-calc"
                    value={formInd.forma_calculo}
                    onChange={(e) => setFormInd({ ...formInd, forma_calculo: e.target.value })}
                  />
                </div>
              </div>
            ) : null}

            <div className="flex justify-end gap-2 border-t border-ufj-line pt-3">
              <Button type="button" variant="ghost" onClick={() => setEditor(null)}>
                Cancelar
              </Button>
              <Button type="submit" disabled={saving}>
                {saving ? 'Salvando…' : 'Salvar'}
              </Button>
            </div>
          </form>
        ) : null}
      </Modal>

      {loading ? (
        <Spinner />
      ) : objetivos.length === 0 ? (
        <p className="border border-ufj-line bg-white px-4 py-8 text-sm text-ufj-muted">
          Nenhum objetivo cadastrado.
        </p>
      ) : (
        <ul className="space-y-2">
          {objetivos.map((objetivo) => {
            const aberto = abertosObj.has(objetivo.id_objetivo)
            const metasDoObj = metasPorObjetivo.get(objetivo.id_objetivo) ?? []
            return (
              <li key={objetivo.id_objetivo} className="border border-ufj-line bg-white">
                <div className="flex flex-wrap items-start gap-2 px-3 py-3">
                  <button
                    type="button"
                    className="min-w-0 flex-1 text-left"
                    onClick={() => toggleObj(objetivo.id_objetivo)}
                    aria-expanded={aberto}
                  >
                    <div className="flex items-start gap-2">
                      <span className="mt-0.5 inline-block w-4 shrink-0 text-ufj-blue" aria-hidden>
                        {aberto ? '▾' : '▸'}
                      </span>
                      <div>
                        <p className="font-semibold text-ufj-blue-dark">
                          {objetivo.codigo}
                          <span className="ml-2 text-xs font-normal text-ufj-muted">
                            {metasDoObj.length} meta{metasDoObj.length === 1 ? '' : 's'}
                          </span>
                        </p>
                        <p className="mt-0.5 text-sm text-ufj-ink">{objetivo.descricao}</p>
                        <p className="mt-1 text-xs text-ufj-muted">{objetivo.macroprocesso}</p>
                      </div>
                    </div>
                  </button>
                  <div className="flex flex-wrap gap-1" onClick={(e) => e.stopPropagation()}>
                    <Button
                      type="button"
                      variant="secondary"
                      onClick={() => void abrirPlanejamento(objetivo)}
                    >
                      Planejamento
                    </Button>
                    {podeEscrever ? (
                      <>
                        <Button
                          type="button"
                          variant="ghost"
                          onClick={() => abrirNovaMeta(objetivo.id_objetivo)}
                        >
                          + Meta
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          onClick={() => abrirEditarObjetivo(objetivo)}
                        >
                          Editar
                        </Button>
                        <Button
                          type="button"
                          variant="danger"
                          onClick={() => void excluirObjetivo(objetivo.id_objetivo)}
                        >
                          Excluir
                        </Button>
                      </>
                    ) : null}
                  </div>
                </div>

                {aberto ? (
                  <div className="border-t border-ufj-line bg-ufj-surface/60 px-3 py-3 pl-8">
                    {metasDoObj.length === 0 ? (
                      <p className="text-sm text-ufj-muted">Nenhuma meta neste objetivo.</p>
                    ) : (
                      <ul className="space-y-2">
                        {metasDoObj.map((meta) => {
                          const metaAberta = abertosMeta.has(meta.id_meta)
                          const inds = indicadoresPorMeta.get(meta.id_meta) ?? []
                          return (
                            <li key={meta.id_meta} className="border border-ufj-line bg-white">
                              <div className="flex flex-wrap items-start gap-2 px-3 py-2">
                                <button
                                  type="button"
                                  className="min-w-0 flex-1 text-left"
                                  onClick={() => toggleMeta(meta.id_meta)}
                                  aria-expanded={metaAberta}
                                >
                                  <div className="flex items-start gap-2">
                                    <span className="mt-0.5 inline-block w-4 shrink-0 text-ufj-blue" aria-hidden>
                                      {metaAberta ? '▾' : '▸'}
                                    </span>
                                    <div>
                                      <p className="font-medium text-ufj-ink">
                                        {meta.codigo}
                                        <span className="ml-2 text-xs font-normal text-ufj-muted">
                                          {inds.length} indicador{inds.length === 1 ? '' : 'es'}
                                        </span>
                                        <span className="ml-2 text-xs font-semibold text-ufj-blue">
                                          {fmtPct(
                                            meta.percentual_manual
                                              ? meta.percentual_andamento
                                              : (meta.percentual_automatico ??
                                                  meta.percentual_andamento),
                                          )}
                                        </span>
                                      </p>
                                      <p className="mt-0.5 text-sm text-ufj-muted">{meta.descricao}</p>
                                      {meta.prazo_sugerido ? (
                                        <p className="mt-1 text-xs text-ufj-muted">Prazo: {meta.prazo_sugerido}</p>
                                      ) : null}
                                      {meta.percentual_manual ? (
                                        <p className="mt-1 text-xs text-amber-800">
                                          {alertaManual({
                                            porNome: meta.percentual_manual_por_nome,
                                            em: meta.percentual_manual_em,
                                            automatico: meta.percentual_automatico,
                                          })}
                                        </p>
                                      ) : meta.percentual_automatico !== null &&
                                        meta.percentual_automatico !== undefined ? (
                                        <p className="mt-1 text-xs text-ufj-muted">
                                          Média dos indicadores: {fmtPct(meta.percentual_automatico)}
                                        </p>
                                      ) : (
                                        <p className="mt-1 text-xs text-ufj-muted">
                                          Sem indicadores — omitida da média do planejamento.
                                        </p>
                                      )}
                                    </div>
                                  </div>
                                </button>
                                {podePlanejar || podeEscrever ? (
                                  <div className="flex flex-wrap gap-1">
                                    {podePlanejar ? (
                                      <>
                                        <Button
                                          type="button"
                                          variant="ghost"
                                          onClick={() => abrirMetaPct(meta)}
                                        >
                                          % Meta
                                        </Button>
                                        {meta.percentual_manual ? (
                                          <Button
                                            type="button"
                                            variant="ghost"
                                            onClick={() => void recalcularMeta(meta)}
                                            disabled={saving}
                                          >
                                            Recalcular %
                                          </Button>
                                        ) : null}
                                      </>
                                    ) : null}
                                    {podeEscrever ? (
                                      <>
                                        <Button
                                          type="button"
                                          variant="ghost"
                                          onClick={() =>
                                            abrirNovoIndicador(meta.id_meta, objetivo.id_objetivo)
                                          }
                                        >
                                          + Indicador
                                        </Button>
                                        <Button
                                          type="button"
                                          variant="ghost"
                                          onClick={() => abrirEditarMeta(meta)}
                                        >
                                          Editar
                                        </Button>
                                        <Button
                                          type="button"
                                          variant="danger"
                                          onClick={() => void excluirMeta(meta.id_meta)}
                                        >
                                          Excluir
                                        </Button>
                                      </>
                                    ) : null}
                                  </div>
                                ) : null}
                              </div>

                              {metaAberta ? (
                                <div className="border-t border-ufj-line bg-ufj-blue-soft/40 px-3 py-2 pl-8">
                                  {inds.length === 0 ? (
                                    <p className="text-sm text-ufj-muted">Nenhum indicador nesta meta.</p>
                                  ) : (
                                    <ul className="space-y-2">
                                      {inds.map((ind) => (
                                        <li
                                          key={ind.id_indicador}
                                          className="flex flex-wrap items-start justify-between gap-2 border border-ufj-line bg-white px-3 py-2"
                                        >
                                          <div className="min-w-0">
                                            <p className="text-sm font-medium text-ufj-ink">{ind.descricao}</p>
                                            {ind.periodicidade ? (
                                              <p className="mt-1 text-xs text-ufj-muted">
                                                Periodicidade: {ind.periodicidade}
                                              </p>
                                            ) : null}
                                            {ind.forma_calculo ? (
                                              <p className="mt-1 text-xs text-ufj-muted">{ind.forma_calculo}</p>
                                            ) : null}
                                          </div>
                                          {podeEscrever ? (
                                            <div className="flex flex-wrap gap-1">
                                              <Button
                                                type="button"
                                                variant="ghost"
                                                onClick={() =>
                                                  abrirEditarIndicador(ind, objetivo.id_objetivo)
                                                }
                                              >
                                                Editar
                                              </Button>
                                              <Button
                                                type="button"
                                                variant="danger"
                                                onClick={() => void excluirIndicador(ind.id_indicador)}
                                              >
                                                Excluir
                                              </Button>
                                            </div>
                                          ) : null}
                                        </li>
                                      ))}
                                    </ul>
                                  )}
                                </div>
                              ) : null}
                            </li>
                          )
                        })}
                      </ul>
                    )}
                  </div>
                ) : null}
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}

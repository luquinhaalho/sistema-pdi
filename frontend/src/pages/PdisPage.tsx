import { useEffect, useState, type FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { Alert } from '../components/ui/Alert'
import { Button, Input, Label } from '../components/ui/Field'
import { Modal } from '../components/ui/Modal'
import { PageHeader } from '../components/ui/PageHeader'
import { Spinner } from '../components/ui/Spinner'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import { mensagemErro } from '../lib/errors'
import { PERFIS_CATALOGO, pode } from '../lib/rbac'
import type { Pdi } from '../types/api'

type FormPdi = {
  ano_inicio: string
  ano_fim: string
  nome: string
}

const formVazio = (): FormPdi => ({
  ano_inicio: String(new Date().getFullYear()),
  ano_fim: String(new Date().getFullYear() + 3),
  nome: '',
})

function fmtPct(valor: string | number) {
  const n = Number(valor)
  if (Number.isNaN(n)) return '—'
  return `${n.toFixed(1)}%`
}

export function PdisPage() {
  const { user } = useAuth()
  const podeGerir = pode(user?.perfil, PERFIS_CATALOGO)

  const [itens, setItens] = useState<Pdi[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [editor, setEditor] = useState<'novo' | Pdi | null>(null)
  const [form, setForm] = useState<FormPdi>(formVazio())

  async function carregar() {
    setLoading(true)
    setError(null)
    try {
      const { data } = await api.get<Pdi[]>('/pdis')
      setItens(data)
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!podeGerir) return
    void carregar()
  }, [podeGerir])

  if (!podeGerir) return <Navigate to="/" replace />

  function abrirNovo() {
    setForm(formVazio())
    setEditor('novo')
    setOk(null)
    setError(null)
  }

  function abrirEditar(item: Pdi) {
    setForm({
      ano_inicio: String(item.ano_inicio),
      ano_fim: String(item.ano_fim),
      nome: item.nome ?? '',
    })
    setEditor(item)
    setOk(null)
    setError(null)
  }

  async function salvar(event: FormEvent) {
    event.preventDefault()
    if (!editor) return
    setSaving(true)
    setError(null)
    try {
      const payload = {
        ano_inicio: Number(form.ano_inicio),
        ano_fim: Number(form.ano_fim),
        nome: form.nome.trim() || null,
      }
      if (editor === 'novo') {
        await api.post<Pdi>('/pdis', payload)
        setOk('PDI criado.')
      } else {
        await api.patch<Pdi>(`/pdis/${editor.id_pdi}`, payload)
        setOk('PDI atualizado.')
      }
      setEditor(null)
      await carregar()
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setSaving(false)
    }
  }

  async function excluir(item: Pdi) {
    if (
      !window.confirm(
        `Excluir ${item.nome || `PDI ${item.ano_inicio}-${item.ano_fim}`}? Só é permitido se não houver objetivos.`,
      )
    ) {
      return
    }
    setError(null)
    try {
      await api.delete(`/pdis/${item.id_pdi}`)
      setOk('PDI excluído.')
      await carregar()
    } catch (err) {
      setError(mensagemErro(err))
    }
  }

  return (
    <div>
      <PageHeader
        title="Ciclos de PDI"
        description="Defina os anos de cada Plano de Desenvolvimento Institucional. Os objetivos ficam vinculados a um ciclo."
        actions={
          <Button type="button" onClick={abrirNovo}>
            Novo PDI
          </Button>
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
        open={!!editor}
        title={editor === 'novo' ? 'Novo PDI' : 'Editar PDI'}
        onClose={() => setEditor(null)}
      >
        {editor ? (
          <form onSubmit={salvar} className="grid gap-3 md:grid-cols-2">
            <div>
              <Label htmlFor="pdi-inicio">Ano de início</Label>
              <Input
                id="pdi-inicio"
                type="number"
                min={1900}
                max={2200}
                value={form.ano_inicio}
                onChange={(e) => setForm({ ...form, ano_inicio: e.target.value })}
                required
                disabled={saving}
              />
            </div>
            <div>
              <Label htmlFor="pdi-fim">Ano de fim</Label>
              <Input
                id="pdi-fim"
                type="number"
                min={1900}
                max={2200}
                value={form.ano_fim}
                onChange={(e) => setForm({ ...form, ano_fim: e.target.value })}
                required
                disabled={saving}
              />
            </div>
            <div className="md:col-span-2">
              <Label htmlFor="pdi-nome">Nome (opcional)</Label>
              <Input
                id="pdi-nome"
                value={form.nome}
                onChange={(e) => setForm({ ...form, nome: e.target.value })}
                placeholder="Ex.: PDI 2028-2031"
                maxLength={120}
                disabled={saving}
              />
            </div>
            <div className="flex justify-end gap-2 border-t border-ufj-line pt-3 md:col-span-2">
              <Button type="button" variant="ghost" onClick={() => setEditor(null)} disabled={saving}>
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
      ) : itens.length === 0 ? (
        <p className="border border-ufj-line bg-white px-4 py-8 text-sm text-ufj-muted">
          Nenhum ciclo cadastrado.
        </p>
      ) : (
        <ul className="grid gap-3 md:grid-cols-2">
          {itens.map((item) => (
            <li key={item.id_pdi} className="border border-ufj-line bg-white p-4">
              <p className="font-display text-lg font-semibold text-ufj-blue-dark">
                {item.nome || `PDI ${item.ano_inicio}-${item.ano_fim}`}
              </p>
              <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
                <div>
                  <dt className="text-xs font-semibold uppercase text-ufj-muted">Ano início</dt>
                  <dd className="text-ufj-ink">{item.ano_inicio}</dd>
                </div>
                <div>
                  <dt className="text-xs font-semibold uppercase text-ufj-muted">Ano fim</dt>
                  <dd className="text-ufj-ink">{item.ano_fim}</dd>
                </div>
                <div>
                  <dt className="text-xs font-semibold uppercase text-ufj-muted">Objetivos</dt>
                  <dd className="text-ufj-ink">{item.quantidade_objetivos}</dd>
                </div>
                <div>
                  <dt className="text-xs font-semibold uppercase text-ufj-muted">Média %</dt>
                  <dd className="text-ufj-ink">{fmtPct(item.media_percentual)}</dd>
                </div>
              </dl>
              <div className="mt-4 flex flex-wrap gap-2">
                <Button type="button" variant="ghost" onClick={() => abrirEditar(item)}>
                  Editar
                </Button>
                <Button type="button" variant="danger" onClick={() => void excluir(item)}>
                  Excluir
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

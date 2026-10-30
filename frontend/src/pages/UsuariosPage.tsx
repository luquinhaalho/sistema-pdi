import { useEffect, useState, type FormEvent } from 'react'
import axios from 'axios'
import { Navigate } from 'react-router-dom'
import { Alert } from '../components/ui/Alert'
import { Button, Input, Label, Select } from '../components/ui/Field'
import { Modal } from '../components/ui/Modal'
import { PageHeader } from '../components/ui/PageHeader'
import { Spinner } from '../components/ui/Spinner'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import { mensagemErro } from '../lib/errors'
import type { Page, Perfil, TipoPessoa, Unidade, Usuario } from '../types/api'

const perfis: Perfil[] = [
  'Administrador',
  'Gestor Estratégico',
  'Gestor de Unidade',
  'Colaborador',
  'Consulta',
]

const empty = {
  email: '',
  senha: '',
  nome: '',
  id_unidade: '',
  categoria: 'Externo',
  tipo: 'Não Informada' as TipoPessoa,
  perfil: 'Consulta' as Perfil,
  cpf: '',
  rg: '',
  data_nascimento: '',
  genero: 'Não Informado',
  cnpj: '',
  razao_social: '',
  nome_fantasia: '',
}

export function UsuariosPage() {
  const { user } = useAuth()
  const isAdmin = user?.perfil === 'Administrador'
  const [items, setItems] = useState<Usuario[]>([])
  const [unidades, setUnidades] = useState<Unidade[]>([])
  const [form, setForm] = useState(empty)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [q, setQ] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [excluirAlvo, setExcluirAlvo] = useState<Usuario | null>(null)
  /** 0 = fechado no modal; 1 = 1ª confirmação; 2 = 2ª confirmação. */
  const [deleteStep, setDeleteStep] = useState(0)
  const [deleting, setDeleting] = useState(false)

  function nomeUnidade(id: number) {
    return unidades.find((u) => u.id_unidade === id)?.nome || `#${id}`
  }

  async function carregar(termo = q) {
    setLoading(true)
    try {
      const [usuariosRes, unidadesRes] = await Promise.all([
        api.get<Page<Usuario>>('/usuarios', {
          params: { limit: 100, q: termo || undefined },
        }),
        api.get<Unidade[]>('/unidades'),
      ])
      setItems(usuariosRes.data.items)
      setUnidades(unidadesRes.data)
      setForm((atual) =>
        atual.id_unidade || !unidadesRes.data[0]
          ? atual
          : { ...atual, id_unidade: String(unidadesRes.data[0].id_unidade) },
      )
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!isAdmin) return
    void carregar()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAdmin])

  if (!isAdmin) {
    return <Navigate to="/" replace />
  }

  function abrirExcluir(item: Usuario) {
    if (item.id_pessoa === user?.id_pessoa) {
      setError('Você não pode excluir o próprio perfil enquanto estiver logado.')
      return
    }
    setExcluirAlvo(item)
    setDeleteStep(1)
    setError(null)
    setOk(null)
  }

  function fecharExcluir() {
    setExcluirAlvo(null)
    setDeleteStep(0)
    setDeleting(false)
  }

  async function confirmarExclusaoPerfil() {
    if (!excluirAlvo) return
    setDeleting(true)
    setError(null)
    try {
      await api.delete(`/usuarios/${excluirAlvo.id_pessoa}`)
      setOk(`Perfil de ${excluirAlvo.nome || excluirAlvo.email} excluído.`)
      if (editingId === excluirAlvo.id_pessoa) {
        setEditingId(null)
        setForm({
          ...empty,
          id_unidade: unidades[0] ? String(unidades[0].id_unidade) : '',
        })
      }
      fecharExcluir()
      await carregar()
    } catch (err) {
      const msg = mensagemErro(err)
      setError(msg)
      // Mantém a 2ª etapa visível com a mensagem; só volta se for 405 (API antiga).
      if (axios.isAxiosError(err) && err.response?.status === 405) {
        setDeleteStep(1)
      }
    } finally {
      setDeleting(false)
    }
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setOk(null)
    const base = {
      email: form.email,
      nome: form.nome || null,
      id_unidade: Number(form.id_unidade),
      categoria: form.categoria,
      tipo: form.tipo,
      perfil: form.perfil,
      fisica:
        form.tipo === 'Física'
          ? {
              cpf: form.cpf,
              rg: form.rg || null,
              data_nascimento: form.data_nascimento,
              genero: form.genero,
            }
          : undefined,
      juridica:
        form.tipo === 'Jurídica'
          ? {
              cnpj: form.cnpj || null,
              razao_social: form.razao_social || null,
              nome_fantasia: form.nome_fantasia || null,
            }
          : undefined,
    }
    try {
      if (editingId) {
        await api.patch(`/usuarios/${editingId}`, base)
        setOk('Usuário atualizado.')
      } else {
        await api.post('/usuarios', { ...base, senha: form.senha })
        setOk('Usuário cadastrado.')
      }
      setForm({
        ...empty,
        id_unidade: unidades[0] ? String(unidades[0].id_unidade) : '',
      })
      setEditingId(null)
      await carregar()
    } catch (err) {
      setError(mensagemErro(err))
    }
  }

  return (
    <div>
      <PageHeader
        title="Usuários"
        description="Cadastro de pessoa física, jurídica e perfil de acesso."
      />
      {error ? <div className="mb-4"><Alert>{error}</Alert></div> : null}
      {ok ? <div className="mb-4"><Alert tone="success">{ok}</Alert></div> : null}

      <div className="mb-4 flex gap-2">
        <Input
          placeholder="Buscar nome ou e-mail"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <Button type="button" variant="secondary" onClick={() => void carregar()}>
          Buscar
        </Button>
      </div>

      <form onSubmit={onSubmit} className="mb-6 grid gap-3 border border-ufj-line bg-white p-4 md:grid-cols-3">
        <div>
          <Label htmlFor="email">E-mail</Label>
          <Input
            id="email"
            type="email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            required
          />
        </div>
        {!editingId ? (
          <div>
            <Label htmlFor="senha">Senha inicial</Label>
            <Input
              id="senha"
              type="password"
              minLength={8}
              value={form.senha}
              onChange={(e) => setForm({ ...form, senha: e.target.value })}
              required
            />
          </div>
        ) : null}
        <div>
          <Label htmlFor="nome">Nome</Label>
          <Input id="nome" value={form.nome} onChange={(e) => setForm({ ...form, nome: e.target.value })} />
        </div>
        <div>
          <Label htmlFor="un">Unidade</Label>
          <Select
            id="un"
            value={form.id_unidade}
            onChange={(e) => setForm({ ...form, id_unidade: e.target.value })}
            required
          >
            <option value="">Selecione</option>
            {unidades.map((u) => (
              <option key={u.id_unidade} value={u.id_unidade}>
                {u.nome}
              </option>
            ))}
          </Select>
        </div>
        <div>
          <Label htmlFor="cat">Categoria</Label>
          <Select
            id="cat"
            value={form.categoria}
            onChange={(e) => setForm({ ...form, categoria: e.target.value })}
          >
            {['Instituição', 'Unidade', 'Curso', 'Docente', 'Técnico', 'Aluno', 'Tercerizado', 'Externo'].map(
              (c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ),
            )}
          </Select>
        </div>
        <div>
          <Label htmlFor="tipo">Tipo</Label>
          <Select
            id="tipo"
            value={form.tipo}
            onChange={(e) => setForm({ ...form, tipo: e.target.value as TipoPessoa })}
          >
            <option value="Não Informada">Não Informada</option>
            <option value="Física">Física</option>
            <option value="Jurídica">Jurídica</option>
          </Select>
        </div>
        <div>
          <Label htmlFor="perfil">Perfil</Label>
          <Select
            id="perfil"
            value={form.perfil}
            onChange={(e) => setForm({ ...form, perfil: e.target.value as Perfil })}
          >
            {perfis.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </Select>
        </div>

        {form.tipo === 'Física' ? (
          <>
            <div>
              <Label htmlFor="cpf">CPF (11 dígitos)</Label>
              <Input
                id="cpf"
                value={form.cpf}
                onChange={(e) => setForm({ ...form, cpf: e.target.value })}
                pattern="\d{11}"
                required
              />
            </div>
            <div>
              <Label htmlFor="rg">RG</Label>
              <Input id="rg" value={form.rg} onChange={(e) => setForm({ ...form, rg: e.target.value })} />
            </div>
            <div>
              <Label htmlFor="dn">Nascimento</Label>
              <Input
                id="dn"
                type="date"
                value={form.data_nascimento}
                onChange={(e) => setForm({ ...form, data_nascimento: e.target.value })}
                required
              />
            </div>
          </>
        ) : null}

        {form.tipo === 'Jurídica' ? (
          <>
            <div>
              <Label htmlFor="cnpj">CNPJ (opcional, 14 dígitos)</Label>
              <Input
                id="cnpj"
                value={form.cnpj}
                onChange={(e) => setForm({ ...form, cnpj: e.target.value })}
                pattern="\d{14}"
              />
            </div>
            <div>
              <Label htmlFor="rs">Razão social</Label>
              <Input
                id="rs"
                value={form.razao_social}
                onChange={(e) => setForm({ ...form, razao_social: e.target.value })}
              />
            </div>
            <div>
              <Label htmlFor="nf">Nome fantasia</Label>
              <Input
                id="nf"
                value={form.nome_fantasia}
                onChange={(e) => setForm({ ...form, nome_fantasia: e.target.value })}
              />
            </div>
          </>
        ) : null}

        <div className="flex gap-2 md:col-span-3">
          <Button type="submit">{editingId ? 'Salvar' : 'Cadastrar usuário'}</Button>
          {editingId ? (
            <Button
              type="button"
              variant="ghost"
              onClick={() => {
                setEditingId(null)
                setForm({
                  ...empty,
                  id_unidade: unidades[0] ? String(unidades[0].id_unidade) : '',
                })
              }}
            >
              Cancelar
            </Button>
          ) : null}
        </div>
      </form>

      {loading ? (
        <Spinner />
      ) : (
        <div className="overflow-x-auto border border-ufj-line bg-white">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-ufj-blue-soft text-ufj-blue-dark">
              <tr>
                <th className="px-3 py-2">Nome</th>
                <th className="px-3 py-2">E-mail</th>
                <th className="px-3 py-2">Unidade</th>
                <th className="px-3 py-2">Perfil</th>
                <th className="px-3 py-2">Tipo</th>
                <th className="px-3 py-2">Ações</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id_pessoa} className="border-t border-ufj-line">
                  <td className="px-3 py-2">{item.nome || '—'}</td>
                  <td className="px-3 py-2">{item.email}</td>
                  <td className="px-3 py-2">{nomeUnidade(item.id_unidade)}</td>
                  <td className="px-3 py-2">{item.perfil}</td>
                  <td className="px-3 py-2">{item.tipo || '—'}</td>
                  <td className="px-3 py-2">
                    <div className="flex flex-wrap gap-1">
                      <Button
                        type="button"
                        variant="ghost"
                        onClick={() => {
                          setEditingId(item.id_pessoa)
                          setForm({
                            ...empty,
                            email: item.email,
                            nome: item.nome || '',
                            id_unidade: String(item.id_unidade),
                            categoria: item.categoria,
                            tipo: item.tipo || 'Não Informada',
                            perfil: item.perfil,
                            cpf: item.fisica?.cpf || '',
                            rg: item.fisica?.rg || '',
                            data_nascimento: item.fisica?.data_nascimento || '',
                            genero: item.fisica?.genero || 'Não Informado',
                            cnpj: item.juridica?.cnpj || '',
                            razao_social: item.juridica?.razao_social || '',
                            nome_fantasia: item.juridica?.nome_fantasia || '',
                          })
                        }}
                      >
                        Editar
                      </Button>
                      <Button
                        type="button"
                        variant="danger"
                        disabled={item.id_pessoa === user?.id_pessoa}
                        onClick={() => abrirExcluir(item)}
                      >
                        Excluir
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Modal
        open={!!excluirAlvo}
        title="Excluir perfil"
        onClose={() => {
          if (!deleting) fecharExcluir()
        }}
      >
        {excluirAlvo ? (
          <div className="space-y-3">
            <p className="text-sm text-ufj-ink">
              Remover o acesso de{' '}
              <span className="font-semibold">
                {excluirAlvo.nome || excluirAlvo.email}
              </span>{' '}
              ({excluirAlvo.perfil})?
            </p>
            <p className="text-xs text-ufj-muted">
              O perfil de login será excluído e a pessoa deixará de aparecer nesta lista. Dados
              históricos vinculados à pessoa são preservados.
            </p>
            {error ? <Alert>{error}</Alert> : null}
            {deleteStep === 1 ? (
              <div className="flex flex-wrap items-center gap-2 border-t border-ufj-line pt-3">
                <p className="text-sm text-ufj-muted">Excluir este perfil?</p>
                <Button
                  type="button"
                  variant="danger"
                  disabled={deleting}
                  onClick={() => setDeleteStep(2)}
                >
                  Sim, continuar
                </Button>
                <Button type="button" variant="ghost" disabled={deleting} onClick={fecharExcluir}>
                  Não
                </Button>
              </div>
            ) : null}
            {deleteStep === 2 ? (
              <div className="flex flex-wrap items-center gap-2 border-t border-ufj-line pt-3">
                <p className="text-sm text-red-800">Última confirmação: a exclusão é permanente.</p>
                <Button
                  type="button"
                  variant="danger"
                  disabled={deleting}
                  onClick={() => void confirmarExclusaoPerfil()}
                >
                  {deleting ? 'Excluindo…' : 'Confirmar exclusão'}
                </Button>
                <Button
                  type="button"
                  variant="ghost"
                  disabled={deleting}
                  onClick={() => setDeleteStep(1)}
                >
                  Voltar
                </Button>
              </div>
            ) : null}
          </div>
        ) : null}
      </Modal>
    </div>
  )
}

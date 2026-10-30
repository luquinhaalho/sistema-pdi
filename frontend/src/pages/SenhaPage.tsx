import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Alert } from '../components/ui/Alert'
import { Button, Input, Label } from '../components/ui/Field'
import { PageHeader } from '../components/ui/PageHeader'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'
import { mensagemErro } from '../lib/errors'
import type { MensagemOut } from '../types/api'

export function SenhaPage() {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [senhaAtual, setSenhaAtual] = useState('')
  const [senhaNova, setSenhaNova] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setOk(null)
    setLoading(true)
    try {
      const { data } = await api.post<MensagemOut>('/auth/senha', {
        senha_atual: senhaAtual,
        senha_nova: senhaNova,
      })
      setOk(data.message)
      await logout()
      navigate('/login', { replace: true })
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-lg">
      <PageHeader
        title="Trocar senha"
        description="Após alterar, o token atual deixa de valer e você precisa entrar de novo."
      />
      <form onSubmit={onSubmit} className="space-y-4 border border-ufj-line bg-white p-4">
        <div>
          <Label htmlFor="atual">Senha atual</Label>
          <Input
            id="atual"
            type="password"
            value={senhaAtual}
            onChange={(e) => setSenhaAtual(e.target.value)}
            required
          />
        </div>
        <div>
          <Label htmlFor="nova">Senha nova</Label>
          <Input
            id="nova"
            type="password"
            minLength={8}
            value={senhaNova}
            onChange={(e) => setSenhaNova(e.target.value)}
            required
          />
        </div>
        {error ? <Alert>{error}</Alert> : null}
        {ok ? <Alert tone="success">{ok}</Alert> : null}
        <Button type="submit" disabled={loading}>
          {loading ? 'Salvando…' : 'Alterar senha'}
        </Button>
      </form>
    </div>
  )
}

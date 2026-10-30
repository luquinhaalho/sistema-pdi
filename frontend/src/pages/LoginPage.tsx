import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import logo from '../assets/logo-ufj.png'
import { Alert } from '../components/ui/Alert'
import { Button, Input, Label } from '../components/ui/Field'
import { useAuth } from '../context/AuthContext'
import { mensagemErro } from '../lib/errors'

export function LoginPage() {
  const { login, token, loading } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('admin@pdi.local')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)

  if (token) return <Navigate to="/" replace />

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await login(email, password)
      const dest = (location.state as { from?: string } | null)?.from || '/'
      navigate(dest, { replace: true })
    } catch (err) {
      setError(mensagemErro(err, 'E-mail ou senha inválidos.'))
    }
  }

  return (
    <div className="relative min-h-screen overflow-hidden bg-ufj-ink text-white">
      <div
        className="pointer-events-none absolute inset-0 opacity-40"
        style={{
          background:
            'radial-gradient(circle at 20% 20%, #003399 0%, transparent 45%), radial-gradient(circle at 80% 70%, #002266 0%, transparent 40%)',
        }}
      />
      <div className="relative mx-auto grid min-h-screen max-w-6xl items-center gap-10 px-6 py-12 lg:grid-cols-2">
        <section className="space-y-6">
          <img src={logo} alt="Universidade Federal de Jataí" className="h-28 w-auto brightness-0 invert" />
          <div>
            <p className="text-sm uppercase tracking-[0.2em] text-white/70">Universidade Federal de Jataí</p>
            <h1 className="mt-2 font-display text-4xl font-bold leading-tight md:text-5xl">
              Monitoramento do PDI
            </h1>
            <p className="mt-3 max-w-md text-base text-white/80">
              Acompanhe objetivos, metas e indicadores do Plano de Desenvolvimento Institucional.
            </p>
          </div>
        </section>

        <form
          onSubmit={onSubmit}
          className="w-full max-w-md justify-self-start rounded border border-white/15 bg-white p-6 text-ufj-ink shadow-xl lg:justify-self-end"
        >
          <h2 className="font-display text-2xl font-semibold text-ufj-blue-dark">Entrar</h2>
          <p className="mt-1 text-sm text-ufj-muted">Use o e-mail e a senha cadastrados na API.</p>

          <div className="mt-6 space-y-4">
            <div>
              <Label htmlFor="email">E-mail</Label>
              <Input
                id="email"
                type="email"
                autoComplete="username"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
            <div>
              <Label htmlFor="password">Senha</Label>
              <Input
                id="password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
            {error ? <Alert>{error}</Alert> : null}
            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? 'Entrando…' : 'Acessar sistema'}
            </Button>
          </div>
        </form>
      </div>
    </div>
  )
}

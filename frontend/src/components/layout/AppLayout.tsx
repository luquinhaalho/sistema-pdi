import { NavLink, Outlet } from 'react-router-dom'
import logo from '../../assets/logo-ufj.png'
import { useAuth } from '../../context/AuthContext'
import { PERFIS_CATALOGO, pode } from '../../lib/rbac'
import { FeedbackWidget } from '../FeedbackWidget'
import { Button } from '../ui/Field'

const links: {
  to: string
  label: string
  end?: boolean
  admin?: boolean
  gestao?: boolean
}[] = [
  { to: '/', label: 'Painel', end: true },
  { to: '/objetivos', label: 'Objetivos' },
  { to: '/execucoes', label: 'Lançamentos' },
  { to: '/pdis', label: 'PDIs', gestao: true },
  { to: '/usuarios', label: 'Usuários', admin: true },
  { to: '/feedbacks', label: 'Feedbacks', admin: true },
  { to: '/senha', label: 'Senha' },
]

export function AppLayout() {
  const { user, logout } = useAuth()
  const podeGestao = pode(user?.perfil, PERFIS_CATALOGO)

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[240px_1fr]">
      <aside className="border-b border-ufj-line bg-white lg:min-h-screen lg:border-b-0 lg:border-r">
        <div className="flex items-center gap-3 border-b border-ufj-line px-4 py-4">
          <img src={logo} alt="UFJ" className="h-12 w-auto" />
          <div>
            <p className="font-display text-sm font-bold leading-tight text-ufj-blue">UFJ</p>
            <p className="text-xs text-ufj-muted">Monitoramento PDI</p>
          </div>
        </div>
        <nav className="flex gap-1 overflow-x-auto p-3 lg:flex-col">
          {links
            .filter((link) => {
              if (link.admin) return user?.perfil === 'Administrador'
              if (link.gestao) return podeGestao
              return true
            })
            .map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                className={({ isActive }) =>
                  `whitespace-nowrap rounded px-3 py-2 text-sm font-medium transition ${
                    isActive
                      ? 'bg-ufj-blue text-white'
                      : 'text-ufj-ink hover:bg-ufj-blue-soft hover:text-ufj-blue'
                  }`
                }
              >
                {link.label}
              </NavLink>
            ))}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-col">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-ufj-line bg-white px-4 py-3 md:px-6">
          <div>
            <p className="text-sm font-semibold text-ufj-ink">{user?.nome || user?.email}</p>
            <p className="text-xs text-ufj-muted">{user?.perfil}</p>
          </div>
          <Button variant="secondary" type="button" onClick={() => void logout()}>
            Sair
          </Button>
        </header>
        <main className="flex-1 px-4 py-6 md:px-6">
          <Outlet />
        </main>
        <FeedbackWidget />
      </div>
    </div>
  )
}

import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AppLayout } from './components/layout/AppLayout'
import { AuthProvider } from './context/AuthContext'
import { DashboardPage } from './pages/DashboardPage'
import { ExecucoesPage } from './pages/ExecucoesPage'
import { FeedbacksPage } from './pages/FeedbacksPage'
import { LoginPage } from './pages/LoginPage'
import { ObjetivosPage } from './pages/ObjetivosPage'
import { PdisPage } from './pages/PdisPage'
import { SenhaPage } from './pages/SenhaPage'
import { UsuariosPage } from './pages/UsuariosPage'
import { ProtectedRoute } from './routes/ProtectedRoute'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route element={<ProtectedRoute />}>
            <Route element={<AppLayout />}>
              <Route index element={<DashboardPage />} />
              <Route path="objetivos" element={<ObjetivosPage />} />
              <Route path="pdis" element={<PdisPage />} />
              <Route path="metas" element={<Navigate to="/objetivos" replace />} />
              <Route path="indicadores" element={<Navigate to="/objetivos" replace />} />
              <Route path="execucoes" element={<ExecucoesPage />} />
              <Route path="usuarios" element={<UsuariosPage />} />
              <Route path="feedbacks" element={<FeedbacksPage />} />
              <Route path="senha" element={<SenhaPage />} />
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}

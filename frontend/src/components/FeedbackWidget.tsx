import { useState } from 'react'
import { useLocation } from 'react-router-dom'
import { api } from '../lib/api'
import { mensagemErro } from '../lib/errors'
import { Alert } from './ui/Alert'
import { Button, Textarea } from './ui/Field'
import { Modal } from './ui/Modal'

const EMOJIS = [
  { nota: 1, emoji: '😢', label: 'Muito triste' },
  { nota: 2, emoji: '😕', label: 'Triste' },
  { nota: 3, emoji: '😐', label: 'Neutro' },
  { nota: 4, emoji: '🙂', label: 'Feliz' },
  { nota: 5, emoji: '😄', label: 'Muito feliz' },
] as const

export function FeedbackWidget() {
  const location = useLocation()
  const [open, setOpen] = useState(false)
  const [nota, setNota] = useState<number | null>(null)
  const [comentario, setComentario] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [ok, setOk] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  function fechar() {
    setOpen(false)
    setNota(null)
    setComentario('')
    setError(null)
    setOk(null)
  }

  async function enviar() {
    if (nota == null) {
      setError('Escolha um emoji antes de enviar.')
      return
    }
    setSaving(true)
    setError(null)
    setOk(null)
    try {
      await api.post('/feedbacks', {
        nota,
        comentario: comentario.trim() || null,
        pagina: location.pathname || '/',
      })
      setOk('Obrigado pelo feedback!')
      setNota(null)
      setComentario('')
      setTimeout(() => fechar(), 1200)
    } catch (err) {
      setError(mensagemErro(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="fixed bottom-5 right-5 z-40 rounded-full border border-ufj-line bg-white px-4 py-3 text-sm font-semibold text-ufj-blue shadow-lg hover:bg-ufj-blue-soft"
        aria-label="Enviar feedback"
      >
        Feedback
      </button>

      <Modal open={open} title="Como está sua experiência?" onClose={fechar}>
        <div className="space-y-4">
          <p className="text-sm text-ufj-muted">
            Página atual: <span className="font-medium text-ufj-ink">{location.pathname || '/'}</span>
          </p>
          <div className="flex flex-wrap justify-center gap-2">
            {EMOJIS.map((item) => (
              <button
                key={item.nota}
                type="button"
                title={item.label}
                aria-label={item.label}
                aria-pressed={nota === item.nota}
                onClick={() => setNota(item.nota)}
                className={`rounded border px-3 py-2 text-2xl transition ${
                  nota === item.nota
                    ? 'border-ufj-blue bg-ufj-blue-soft scale-110'
                    : 'border-ufj-line bg-white hover:border-ufj-blue'
                }`}
              >
                {item.emoji}
              </button>
            ))}
          </div>
          <div>
            <label htmlFor="feedback-comentario" className="mb-1 block text-xs font-semibold uppercase tracking-wide text-ufj-muted">
              Comentário (opcional)
            </label>
            <Textarea
              id="feedback-comentario"
              value={comentario}
              onChange={(e) => setComentario(e.target.value)}
              maxLength={1000}
              placeholder="Conte o que funcionou bem ou o que pode melhorar…"
            />
          </div>
          {error ? <Alert>{error}</Alert> : null}
          {ok ? <Alert tone="success">{ok}</Alert> : null}
          <div className="flex justify-end gap-2">
            <Button type="button" variant="ghost" onClick={fechar}>
              Cancelar
            </Button>
            <Button type="button" onClick={() => void enviar()} disabled={saving || nota == null}>
              {saving ? 'Enviando…' : 'Enviar'}
            </Button>
          </div>
        </div>
      </Modal>
    </>
  )
}

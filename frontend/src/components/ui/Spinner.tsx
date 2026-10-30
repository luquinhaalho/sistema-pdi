export function Spinner({ label = 'Carregando…' }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 text-sm text-ufj-muted" role="status">
      <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-ufj-line border-t-ufj-blue" />
      {label}
    </div>
  )
}

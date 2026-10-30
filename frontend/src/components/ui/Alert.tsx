export function Alert({
  tone = 'error',
  children,
}: {
  tone?: 'error' | 'success' | 'info'
  children: React.ReactNode
}) {
  const styles = {
    error: 'border-red-300 bg-red-50 text-red-900',
    success: 'border-emerald-300 bg-emerald-50 text-emerald-900',
    info: 'border-ufj-line bg-white text-ufj-ink',
  }[tone]

  return (
    <div role="alert" className={`rounded border px-3 py-2 text-sm ${styles}`}>
      {children}
    </div>
  )
}

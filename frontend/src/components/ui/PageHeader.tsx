export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string
  description?: string
  actions?: React.ReactNode
}) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-ufj-line pb-4">
      <div>
        <h1 className="font-display text-2xl font-semibold text-ufj-blue-dark">{title}</h1>
        {description ? <p className="mt-1 max-w-2xl text-sm text-ufj-muted">{description}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
    </header>
  )
}

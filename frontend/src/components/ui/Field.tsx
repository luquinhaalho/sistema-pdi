import type { InputHTMLAttributes, SelectHTMLAttributes, TextareaHTMLAttributes } from 'react'

const fieldClass =
  'w-full rounded border border-ufj-line bg-white px-3 py-2 text-sm text-ufj-ink outline-none transition focus:border-ufj-blue focus:ring-2 focus:ring-ufj-blue/20'

export function Label({ children, htmlFor }: { children: React.ReactNode; htmlFor?: string }) {
  return (
    <label htmlFor={htmlFor} className="mb-1 block text-xs font-semibold uppercase tracking-wide text-ufj-muted">
      {children}
    </label>
  )
}

export function Input(props: InputHTMLAttributes<HTMLInputElement>) {
  return <input {...props} className={`${fieldClass} ${props.className ?? ''}`} />
}

export function Select(props: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select {...props} className={`${fieldClass} ${props.className ?? ''}`} />
}

export function Textarea(props: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea {...props} className={`${fieldClass} min-h-24 ${props.className ?? ''}`} />
}

export function Button({
  variant = 'primary',
  className = '',
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
}) {
  const variants = {
    primary: 'bg-ufj-blue text-white hover:bg-ufj-blue-dark disabled:bg-ufj-blue/50',
    secondary: 'border border-ufj-blue bg-white text-ufj-blue hover:bg-ufj-blue-soft',
    ghost: 'bg-transparent text-ufj-muted hover:bg-ufj-blue-soft hover:text-ufj-blue',
    danger: 'bg-ufj-ink text-white hover:bg-black',
  }
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center rounded px-3 py-2 text-sm font-semibold transition disabled:cursor-not-allowed ${variants[variant]} ${className}`}
    />
  )
}

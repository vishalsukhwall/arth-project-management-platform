import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'

const STYLES = {
  error: 'bg-rose-50 border-rose-200 text-rose-800',
  success: 'bg-emerald-50 border-emerald-200 text-emerald-800',
  info: 'bg-indigo-50 border-indigo-200 text-indigo-800',
}

const ICONS = {
  error: AlertCircle,
  success: CheckCircle2,
  info: Info,
}

export default function AlertBanner({ type = 'error', message, onClose, className = '' }) {
  if (!message) return null
  const Icon = ICONS[type] || AlertCircle

  return (
    <div
      role="alert"
      className={`flex items-start gap-3 rounded-lg border px-4 py-3 text-sm ${STYLES[type] || STYLES.error} ${className}`}
    >
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <p className="flex-1 leading-relaxed">{message}</p>
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          className="rounded p-0.5 opacity-70 hover:opacity-100"
          aria-label="Dismiss alert"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  )
}

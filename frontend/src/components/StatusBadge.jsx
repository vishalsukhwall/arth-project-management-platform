const STATUS_CLASSES = {
  Todo: 'bg-slate-100 text-slate-700 border-slate-200',
  'In Progress': 'bg-amber-50 text-amber-700 border-amber-200',
  Completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
}

const PRIORITY_CLASSES = {
  Low: 'bg-sky-50 text-sky-700 border-sky-200',
  Medium: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  High: 'bg-rose-50 text-rose-700 border-rose-200',
}

export function StatusBadge({ status }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${
        STATUS_CLASSES[status] || STATUS_CLASSES.Todo
      }`}
    >
      {status}
    </span>
  )
}

export function PriorityBadge({ priority }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${
        PRIORITY_CLASSES[priority] || PRIORITY_CLASSES.Medium
      }`}
    >
      {priority}
    </span>
  )
}

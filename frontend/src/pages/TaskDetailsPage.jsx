import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Calendar, Clock, Save, ShieldAlert, Trash2, User } from 'lucide-react'
import AlertBanner from '../components/AlertBanner'
import LoadingSpinner from '../components/LoadingSpinner'
import { PriorityBadge, StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../hooks/useAuth'
import { projectService } from '../services/projectService'
import { taskService } from '../services/taskService'
import {
  extractErrorMessage,
  formatDate,
  formatDateTime,
  toInputDateValue,
} from '../utils/formatters'

export default function TaskDetailsPage() {
  const { taskId } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()

  const [task, setTask] = useState(null)
  const [members, setMembers] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const [alert, setAlert] = useState({ type: 'error', message: '' })

  // Editable form state
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [assigneeId, setAssigneeId] = useState('')
  const [priority, setPriority] = useState('Medium')
  const [status, setStatus] = useState('Todo')
  const [dueDate, setDueDate] = useState('')

  const syncForm = (taskData) => {
    setTitle(taskData.title || '')
    setDescription(taskData.description || '')
    setAssigneeId(taskData.assignee_id ? String(taskData.assignee_id) : '')
    setPriority(taskData.priority || 'Medium')
    setStatus(taskData.status || 'Todo')
    setDueDate(toInputDateValue(taskData.due_date))
  }

  const loadTask = useCallback(async () => {
    setLoading(true)
    setAlert({ type: 'error', message: '' })
    try {
      const taskData = await taskService.getTask(taskId)
      setTask(taskData)
      syncForm(taskData)
      const memberList = await projectService.listMembers(taskData.project_id)
      setMembers(memberList)
    } catch (err) {
      setAlert({
        type: 'error',
        message: extractErrorMessage(err, 'Unable to load task details.'),
      })
    } finally {
      setLoading(false)
    }
  }, [taskId])

  useEffect(() => {
    loadTask()
  }, [loadTask])

  const canEdit = Boolean(
    task && user && (task.created_by === user.id || task.assignee_id === user.id),
  )
  const isProjectOwner = Boolean(task && user && task.project_owner_id === user.id)
  const canDelete = Boolean(isProjectOwner && task?.status === 'Todo')

  const handleSave = async (e) => {
    e.preventDefault()
    setAlert({ type: 'error', message: '' })

    if (!title.trim()) {
      setAlert({ type: 'error', message: 'Task title cannot be empty.' })
      return
    }

    setSaving(true)
    try {
      const updated = await taskService.updateTask(taskId, {
        title: title.trim(),
        description: description.trim() ? description : null,
        assignee_id: assigneeId ? Number(assigneeId) : null,
        priority,
        status,
        due_date: dueDate ? new Date(`${dueDate}T23:59:59Z`).toISOString() : null,
      })
      setTask(updated)
      syncForm(updated)
      setAlert({ type: 'success', message: 'Task updated successfully.' })
    } catch (err) {
      setAlert({
        type: 'error',
        message: extractErrorMessage(err, 'Failed to update task.'),
      })
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!window.confirm(`Delete task "${task?.title}"? This action cannot be undone.`)) {
      return
    }
    setDeleting(true)
    setAlert({ type: 'error', message: '' })
    try {
      await taskService.deleteTask(taskId)
      navigate(`/projects/${task.project_id}`, { replace: true })
    } catch (err) {
      setAlert({
        type: 'error',
        message: extractErrorMessage(err, 'Failed to delete task.'),
      })
      setDeleting(false)
    }
  }

  if (loading) {
    return <LoadingSpinner label="Loading task details..." />
  }

  if (!task) {
    return (
      <div className="space-y-4">
        <Link
          to="/tasks"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-indigo-600 hover:text-indigo-500"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Tasks
        </Link>
        <AlertBanner type="error" message={alert.message || 'Task not found.'} />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to={`/projects/${task.project_id}`}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 hover:text-indigo-600"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to {task.project_name}
        </Link>

        {canDelete && (
          <button
            type="button"
            disabled={deleting}
            onClick={handleDelete}
            className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2 text-sm font-medium text-rose-700 hover:bg-rose-100 disabled:opacity-60"
          >
            <Trash2 className="h-4 w-4" />
            {deleting ? 'Deleting...' : 'Delete Task'}
          </button>
        )}
      </div>

      <AlertBanner
        type={alert.type}
        message={alert.message}
        onClose={() => setAlert({ type: 'error', message: '' })}
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Edit Form */}
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          <div className="mb-5 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
            <div>
              <span className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
                {task.project_name} · Task #{task.id}
              </span>
              <h1 className="mt-1 text-xl font-bold text-slate-900">{task.title}</h1>
            </div>
            <div className="flex items-center gap-2">
              <PriorityBadge priority={task.priority} />
              <StatusBadge status={task.status} />
            </div>
          </div>

          {!canEdit && (
            <div className="mb-5 flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-800">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
              <p>
                Read-only view: Under PBAC Policy 5, only the task creator or current
                assignee can modify this task. Attempting to submit changes will be denied
                by the policy engine.
              </p>
            </div>
          )}

          <form onSubmit={handleSave} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700">
                Title <span className="text-rose-500">*</span>
              </label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                maxLength={200}
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                required
              />
            </div>

            <div>
              <label className="mb-1.5 block text-sm font-medium text-slate-700">
                Description
              </label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={4}
                placeholder="Provide clear task details (required before marking as Completed)..."
                className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700">
                  Status
                </label>
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                >
                  <option value="Todo">Todo</option>
                  <option value="In Progress">In Progress</option>
                  <option value="Completed">Completed</option>
                </select>
                <p className="mt-1 text-[11px] text-slate-400">
                  Completing requires an assignee and non-empty description.
                </p>
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700">
                  Priority
                </label>
                <select
                  value={priority}
                  onChange={(e) => setPriority(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                >
                  <option value="Low">Low</option>
                  <option value="Medium">Medium</option>
                  <option value="High">High</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700">
                  Assignee
                </label>
                <select
                  value={assigneeId}
                  onChange={(e) => setAssigneeId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                >
                  <option value="">Unassigned</option>
                  {members.map((m) => (
                    <option key={m.user_id} value={m.user_id}>
                      {m.name} ({m.email})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium text-slate-700">
                  Due Date
                </label>
                <input
                  type="date"
                  value={dueDate}
                  onChange={(e) => setDueDate(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
            </div>

            <div className="flex justify-end pt-2">
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
              >
                <Save className="h-4 w-4" />
                {saving ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </form>
        </div>

        {/* Metadata Sidebar */}
        <div className="space-y-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-base font-semibold text-slate-900">Task Metadata</h2>
            <dl className="mt-4 space-y-4 text-sm">
              <div>
                <dt className="text-xs font-medium text-slate-500">Created By</dt>
                <dd className="mt-1 flex items-center gap-2 font-medium text-slate-900">
                  <User className="h-4 w-4 text-slate-400" />
                  {task.creator?.name}
                  <span className="text-xs font-normal text-slate-500">
                    ({task.creator?.email})
                  </span>
                </dd>
              </div>

              <div>
                <dt className="text-xs font-medium text-slate-500">Current Assignee</dt>
                <dd className="mt-1 flex items-center gap-2 font-medium text-slate-900">
                  <User className="h-4 w-4 text-slate-400" />
                  {task.assignee ? (
                    <>
                      {task.assignee.name}
                      <span className="text-xs font-normal text-slate-500">
                        ({task.assignee.email})
                      </span>
                    </>
                  ) : (
                    <span className="text-slate-400">Unassigned</span>
                  )}
                </dd>
              </div>

              <div>
                <dt className="text-xs font-medium text-slate-500">Due Date</dt>
                <dd className="mt-1 flex items-center gap-2 text-slate-700">
                  <Calendar className="h-4 w-4 text-slate-400" />
                  {formatDate(task.due_date)}
                </dd>
              </div>

              <div>
                <dt className="text-xs font-medium text-slate-500">Created At</dt>
                <dd className="mt-1 flex items-center gap-2 text-slate-700">
                  <Clock className="h-4 w-4 text-slate-400" />
                  {formatDateTime(task.created_at)}
                </dd>
              </div>

              <div>
                <dt className="text-xs font-medium text-slate-500">Last Updated</dt>
                <dd className="mt-1 flex items-center gap-2 text-slate-700">
                  <Clock className="h-4 w-4 text-slate-400" />
                  {formatDateTime(task.updated_at)}
                </dd>
              </div>
            </dl>

            {isProjectOwner && task.status !== 'Todo' && (
              <p className="mt-5 rounded-lg bg-slate-50 p-3 text-xs text-slate-500">
                Delete is disabled because Policy 6 only permits deleting tasks in{' '}
                <strong>Todo</strong> status.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

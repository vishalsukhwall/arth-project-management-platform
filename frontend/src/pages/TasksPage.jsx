import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Calendar, ChevronLeft, ChevronRight, Search } from 'lucide-react'
import AlertBanner from '../components/AlertBanner'
import LoadingSpinner from '../components/LoadingSpinner'
import { PriorityBadge, StatusBadge } from '../components/StatusBadge'
import { projectService } from '../services/projectService'
import { taskService } from '../services/taskService'
import { extractErrorMessage, formatDate } from '../utils/formatters'

export default function TasksPage() {
  const [tasksData, setTasksData] = useState({
    items: [],
    page: 1,
    limit: 10,
    total: 0,
    total_pages: 1,
  })
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [priorityFilter, setPriorityFilter] = useState('')
  const [projectId, setProjectId] = useState('')
  const [assignedToMe, setAssignedToMe] = useState(false)
  const [page, setPage] = useState(1)

  useEffect(() => {
    projectService
      .listProjects()
      .then(setProjects)
      .catch(() => {})
  }, [])

  const fetchTasks = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await taskService.listGlobalTasks({
        search,
        status: statusFilter,
        priority: priorityFilter,
        project_id: projectId,
        assigned_to_me: assignedToMe || undefined,
        page,
        limit: 10,
      })
      setTasksData(data)
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load tasks.'))
    } finally {
      setLoading(false)
    }
  }, [search, statusFilter, priorityFilter, projectId, assignedToMe, page])

  useEffect(() => {
    fetchTasks()
  }, [fetchTasks])

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Tasks Explorer</h1>
          <p className="mt-1 text-sm text-slate-500">
            Search and filter tasks across all projects you belong to.
          </p>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 shadow-sm">
          <input
            type="checkbox"
            checked={assignedToMe}
            onChange={(e) => {
              setAssignedToMe(e.target.checked)
              setPage(1)
            }}
            className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
          />
          Assigned to me only
        </label>
      </div>

      <AlertBanner type="error" message={error} onClose={() => setError('')} />

      {/* Filter Bar */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            placeholder="Search title or description..."
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>

        <select
          value={projectId}
          onChange={(e) => {
            setProjectId(e.target.value)
            setPage(1)
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        >
          <option value="">All Accessible Projects</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>

        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value)
            setPage(1)
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        >
          <option value="">All Statuses</option>
          <option value="Todo">Todo</option>
          <option value="In Progress">In Progress</option>
          <option value="Completed">Completed</option>
        </select>

        <select
          value={priorityFilter}
          onChange={(e) => {
            setPriorityFilter(e.target.value)
            setPage(1)
          }}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
        >
          <option value="">All Priorities</option>
          <option value="Low">Low</option>
          <option value="Medium">Medium</option>
          <option value="High">High</option>
        </select>
      </div>

      {/* Results */}
      <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
        {loading ? (
          <LoadingSpinner label="Searching tasks..." />
        ) : tasksData.items.length === 0 ? (
          <div className="px-6 py-16 text-center">
            <p className="text-sm font-medium text-slate-700">No tasks match your filters</p>
            <p className="mt-1 text-xs text-slate-400">
              Tasks from your projects will appear here once created.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {tasksData.items.map((task) => (
              <Link
                key={task.id}
                to={`/tasks/${task.id}`}
                className="block px-6 py-4 transition-colors hover:bg-slate-50"
              >
                <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600">
                        {task.project_name}
                      </span>
                      <h3 className="truncate font-semibold text-slate-900">{task.title}</h3>
                    </div>
                    <p className="mt-1 line-clamp-1 text-xs text-slate-500">
                      {task.description || 'No description provided.'}
                    </p>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <PriorityBadge priority={task.priority} />
                    <StatusBadge status={task.status} />
                  </div>
                </div>

                <div className="mt-2.5 flex flex-wrap items-center gap-4 text-xs text-slate-500">
                  <span>Creator: {task.creator?.name}</span>
                  <span>
                    Assignee: {task.assignee ? task.assignee.name : 'Unassigned'}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Calendar className="h-3.5 w-3.5" />
                    {formatDate(task.due_date)}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}

        {tasksData.total > 0 && (
          <div className="flex items-center justify-between border-t border-slate-100 px-6 py-3.5 text-xs text-slate-500">
            <span>
              Page <strong>{tasksData.page}</strong> of{' '}
              <strong>{tasksData.total_pages}</strong> ({tasksData.total} total)
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                Prev
              </button>
              <button
                type="button"
                disabled={page >= tasksData.total_pages}
                onClick={() => setPage((p) => p + 1)}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1.5 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
              >
                Next
                <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

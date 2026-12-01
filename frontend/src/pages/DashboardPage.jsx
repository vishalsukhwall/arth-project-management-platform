import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Clock,
  FolderKanban,
  ListTodo,
  Users,
} from 'lucide-react'
import AlertBanner from '../components/AlertBanner'
import LoadingSpinner from '../components/LoadingSpinner'
import { PriorityBadge, StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../hooks/useAuth'
import { dashboardService } from '../services/dashboardService'
import { extractErrorMessage, formatDate } from '../utils/formatters'

export default function DashboardPage() {
  const { user } = useAuth()
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    async function fetchDashboard() {
      setLoading(true)
      setError('')
      try {
        const data = await dashboardService.getStats()
        if (active) setStats(data)
      } catch (err) {
        if (active) setError(extractErrorMessage(err, 'Failed to load dashboard data.'))
      } finally {
        if (active) setLoading(false)
      }
    }
    fetchDashboard()
    return () => {
      active = false
    }
  }, [])

  if (loading) {
    return <LoadingSpinner label="Loading workspace overview..." />
  }

  const kpis = [
    {
      label: 'Total Projects',
      value: stats?.total_projects ?? 0,
      icon: FolderKanban,
      accent: 'bg-indigo-50 text-indigo-600',
    },
    {
      label: 'Active Projects',
      value: stats?.active_projects ?? 0,
      icon: Activity,
      accent: 'bg-sky-50 text-sky-600',
    },
    {
      label: 'Total Tasks',
      value: stats?.total_tasks ?? 0,
      icon: ListTodo,
      accent: 'bg-slate-100 text-slate-700',
    },
    {
      label: 'Completed Tasks',
      value: stats?.completed_tasks ?? 0,
      icon: CheckCircle2,
      accent: 'bg-emerald-50 text-emerald-600',
    },
    {
      label: 'Pending Tasks',
      value: stats?.pending_tasks ?? 0,
      icon: Clock,
      accent: 'bg-amber-50 text-amber-600',
    },
  ]

  return (
    <div className="space-y-8">
      {/* Welcome Banner */}
      <div className="rounded-2xl bg-gradient-to-r from-indigo-600 to-indigo-500 p-6 text-white shadow-sm sm:p-8">
        <h1 className="text-2xl font-bold sm:text-3xl">
          Welcome back, {user?.name}
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-indigo-100 sm:text-base">
          Here is an overview of the projects you belong to and their active tasks.
          All access is enforced dynamically via centralized Policy-Based Access Control.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link
            to="/projects"
            className="inline-flex items-center gap-2 rounded-lg bg-white px-4 py-2 text-sm font-semibold text-indigo-600 shadow-sm hover:bg-indigo-50"
          >
            View Projects
            <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            to="/tasks"
            className="inline-flex items-center gap-2 rounded-lg border border-indigo-400/60 bg-indigo-700/40 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700/60"
          >
            Browse Tasks
          </Link>
        </div>
      </div>

      <AlertBanner type="error" message={error} onClose={() => setError('')} />

      {/* 5 KPI Summary Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {kpis.map(({ label, value, icon: Icon, accent }) => (
          <div
            key={label}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                {label}
              </span>
              <div className={`rounded-lg p-2 ${accent}`}>
                <Icon className="h-4 w-4" />
              </div>
            </div>
            <p className="mt-3 text-3xl font-bold text-slate-900">{value}</p>
          </div>
        ))}
      </div>

      {/* Recent Projects & Recent Tasks */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Recent Projects */}
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
            <h2 className="text-base font-semibold text-slate-900">Recent Projects</h2>
            <Link
              to="/projects"
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-500"
            >
              See all
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {stats?.recent_projects?.length > 0 ? (
              stats.recent_projects.map((project) => (
                <Link
                  key={project.id}
                  to={`/projects/${project.id}`}
                  className="block px-6 py-4 transition-colors hover:bg-slate-50"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-slate-900">
                        {project.name}
                      </p>
                      <p className="mt-0.5 line-clamp-1 text-xs text-slate-500">
                        {project.description || 'No description provided'}
                      </p>
                    </div>
                    <span className="shrink-0 text-xs text-slate-400">
                      {formatDate(project.created_at)}
                    </span>
                  </div>
                  <div className="mt-2.5 flex items-center gap-4 text-xs text-slate-500">
                    <span className="inline-flex items-center gap-1">
                      <Users className="h-3.5 w-3.5" />
                      {project.member_count} members
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <ListTodo className="h-3.5 w-3.5" />
                      {project.task_count} tasks
                    </span>
                  </div>
                </Link>
              ))
            ) : (
              <div className="px-6 py-10 text-center">
                <p className="text-sm font-medium text-slate-600">No projects yet</p>
                <p className="mt-1 text-xs text-slate-400">
                  Create a project or ask a teammate to invite you.
                </p>
              </div>
            )}
          </div>
        </section>

        {/* Recent Tasks */}
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
            <h2 className="text-base font-semibold text-slate-900">Recent Tasks</h2>
            <Link
              to="/tasks"
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-500"
            >
              See all
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {stats?.recent_tasks?.length > 0 ? (
              stats.recent_tasks.map((task) => (
                <Link
                  key={task.id}
                  to={`/tasks/${task.id}`}
                  className="block px-6 py-4 transition-colors hover:bg-slate-50"
                >
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-slate-900">{task.title}</p>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {task.project_name} ·{' '}
                        {task.assignee ? `Assigned to ${task.assignee.name}` : 'Unassigned'}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1.5">
                      <PriorityBadge priority={task.priority} />
                      <StatusBadge status={task.status} />
                    </div>
                  </div>
                </Link>
              ))
            ) : (
              <div className="px-6 py-10 text-center">
                <p className="text-sm font-medium text-slate-600">No tasks yet</p>
                <p className="mt-1 text-xs text-slate-400">
                  Open any project to start creating tasks.
                </p>
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  )
}

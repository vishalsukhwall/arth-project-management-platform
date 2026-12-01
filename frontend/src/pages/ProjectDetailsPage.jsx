import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  Calendar,
  ChevronLeft,
  ChevronRight,
  Edit3,
  Plus,
  Search,
  Trash2,
  UserMinus,
  UserPlus,
  Users,
} from 'lucide-react'
import AlertBanner from '../components/AlertBanner'
import CreateProjectModal from '../components/CreateProjectModal'
import CreateTaskModal from '../components/CreateTaskModal'
import LoadingSpinner from '../components/LoadingSpinner'
import { PriorityBadge, StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../hooks/useAuth'
import { projectService } from '../services/projectService'
import { taskService } from '../services/taskService'
import { extractErrorMessage, formatDate } from '../utils/formatters'

export default function ProjectDetailsPage() {
  const { projectId } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()

  const [project, setProject] = useState(null)
  const [members, setMembers] = useState([])
  const [tasksData, setTasksData] = useState({
    items: [],
    page: 1,
    limit: 6,
    total: 0,
    total_pages: 1,
  })

  const [loading, setLoading] = useState(true)
  const [tasksLoading, setTasksLoading] = useState(false)
  const [pageError, setPageError] = useState('')
  const [memberAlert, setMemberAlert] = useState({ type: 'error', message: '' })

  // Filters & Pagination
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [priorityFilter, setPriorityFilter] = useState('')
  const [page, setPage] = useState(1)

  // Modals & Member Form
  const [isEditModalOpen, setIsEditModalOpen] = useState(false)
  const [isCreateTaskOpen, setIsCreateTaskOpen] = useState(false)
  const [memberEmail, setMemberEmail] = useState('')
  const [addingMember, setAddingMember] = useState(false)

  const loadProjectAndMembers = useCallback(async () => {
    setLoading(true)
    setPageError('')
    try {
      const [projData, memberList] = await Promise.all([
        projectService.getProject(projectId),
        projectService.listMembers(projectId),
      ])
      setProject(projData)
      setMembers(memberList)
    } catch (err) {
      setPageError(extractErrorMessage(err, 'Unable to load project details.'))
    } finally {
      setLoading(false)
    }
  }, [projectId])

  const loadTasks = useCallback(async () => {
    setTasksLoading(true)
    try {
      const data = await taskService.listProjectTasks(projectId, {
        search,
        status: statusFilter,
        priority: priorityFilter,
        page,
        limit: 6,
      })
      setTasksData(data)
    } catch (err) {
      setPageError(extractErrorMessage(err, 'Failed to load project tasks.'))
    } finally {
      setTasksLoading(false)
    }
  }, [projectId, search, statusFilter, priorityFilter, page])

  useEffect(() => {
    loadProjectAndMembers()
  }, [loadProjectAndMembers])

  useEffect(() => {
    if (project) {
      loadTasks()
    }
  }, [project, loadTasks])

  const isOwner = Boolean(project && user && project.owner_id === user.id)

  const handleUpdateProject = async (payload) => {
    const updated = await projectService.updateProject(projectId, payload)
    setProject(updated)
  }

  const handleDeleteProject = async () => {
    if (
      !window.confirm(
        `Delete project "${project?.name}"? All members and tasks in this project will be permanently deleted.`,
      )
    ) {
      return
    }
    try {
      await projectService.deleteProject(projectId)
      navigate('/projects', { replace: true })
    } catch (err) {
      setPageError(extractErrorMessage(err, 'Failed to delete project.'))
    }
  }

  const handleAddMember = async (e) => {
    e.preventDefault()
    setMemberAlert({ type: 'error', message: '' })
    if (!memberEmail.trim()) {
      setMemberAlert({ type: 'error', message: 'Please enter a user email address.' })
      return
    }
    setAddingMember(true)
    try {
      await projectService.addMember(projectId, { email: memberEmail.trim() })
      setMemberEmail('')
      setMemberAlert({ type: 'success', message: 'Member added successfully.' })
      await loadProjectAndMembers()
    } catch (err) {
      setMemberAlert({
        type: 'error',
        message: extractErrorMessage(err, 'Failed to add member.'),
      })
    } finally {
      setAddingMember(false)
    }
  }

  const handleRemoveMember = async (member) => {
    if (
      !window.confirm(
        `Remove ${member.name} from this project? Any tasks assigned to them will become unassigned.`,
      )
    ) {
      return
    }
    setMemberAlert({ type: 'error', message: '' })
    try {
      await projectService.removeMember(projectId, member.user_id)
      setMemberAlert({
        type: 'success',
        message: `${member.name} removed and their tasks were unassigned.`,
      })
      await Promise.all([loadProjectAndMembers(), loadTasks()])
    } catch (err) {
      setMemberAlert({
        type: 'error',
        message: extractErrorMessage(err, 'Failed to remove member.'),
      })
    }
  }

  const handleCreateTask = async (payload) => {
    await taskService.createTask(projectId, payload)
    setPage(1)
    await Promise.all([loadProjectAndMembers(), loadTasks()])
  }

  if (loading) {
    return <LoadingSpinner label="Loading project workspace..." />
  }

  if (pageError && !project) {
    return (
      <div className="space-y-4">
        <Link
          to="/projects"
          className="inline-flex items-center gap-2 text-sm font-medium text-indigo-600 hover:text-indigo-500"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Projects
        </Link>
        <AlertBanner type="error" message={pageError} />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <Link
          to="/projects"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 hover:text-indigo-600"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Projects
        </Link>
      </div>

      <AlertBanner type="error" message={pageError} onClose={() => setPageError('')} />

      {/* Project Header */}
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-2xl font-bold text-slate-900">{project?.name}</h1>
              {isOwner && (
                <span className="rounded-full bg-indigo-50 px-3 py-0.5 text-xs font-semibold text-indigo-700">
                  You are Owner
                </span>
              )}
            </div>
            <p className="mt-2 max-w-3xl text-sm text-slate-600">
              {project?.description || 'No description provided.'}
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-4 text-xs text-slate-500">
              <span>
                Owner: <strong className="text-slate-700">{project?.owner?.name}</strong>
              </span>
              <span>Created {formatDate(project?.created_at)}</span>
              <span>{project?.member_count} members</span>
              <span>{project?.task_count} tasks</span>
            </div>
          </div>

          {isOwner && (
            <div className="flex shrink-0 items-center gap-2.5">
              <button
                type="button"
                onClick={() => setIsEditModalOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                <Edit3 className="h-4 w-4" />
                Edit Project
              </button>
              <button
                type="button"
                onClick={handleDeleteProject}
                className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2 text-sm font-medium text-rose-700 hover:bg-rose-100"
              >
                <Trash2 className="h-4 w-4" />
                Delete Project
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Main Grid: Tasks (left 2 cols) & Members (right 1 col) */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Task Management Section */}
        <div className="space-y-4 lg:col-span-2">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <h2 className="text-lg font-semibold text-slate-900">Project Tasks</h2>
              <button
                type="button"
                onClick={() => setIsCreateTaskOpen(true)}
                className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
              >
                <Plus className="h-4 w-4" />
                New Task
              </button>
            </div>

            {/* Filters */}
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value)
                    setPage(1)
                  }}
                  placeholder="Search tasks..."
                  className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>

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

            {/* Task List */}
            <div className="mt-5">
              {tasksLoading ? (
                <LoadingSpinner label="Loading tasks..." />
              ) : tasksData.items.length === 0 ? (
                <div className="rounded-xl border border-dashed border-slate-200 py-12 text-center">
                  <p className="text-sm font-medium text-slate-600">
                    No matching tasks found
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    Try adjusting your filters or create a new task.
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  {tasksData.items.map((task) => (
                    <Link
                      key={task.id}
                      to={`/tasks/${task.id}`}
                      className="block rounded-xl border border-slate-200 p-4 transition-all hover:border-indigo-300 hover:bg-slate-50/60"
                    >
                      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                        <div className="min-w-0">
                          <h3 className="font-semibold text-slate-900">{task.title}</h3>
                          <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                            {task.description || 'No description added yet.'}
                          </p>
                        </div>
                        <div className="flex shrink-0 items-center gap-2">
                          <PriorityBadge priority={task.priority} />
                          <StatusBadge status={task.status} />
                        </div>
                      </div>

                      <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-slate-500">
                        <span>
                          Creator: <strong className="text-slate-700">{task.creator?.name}</strong>
                        </span>
                        <span>
                          Assignee:{' '}
                          <strong className="text-slate-700">
                            {task.assignee ? task.assignee.name : 'Unassigned'}
                          </strong>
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
            </div>

            {/* Pagination */}
            {tasksData.total > 0 && (
              <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4 text-xs text-slate-500">
                <span>
                  Page <strong>{tasksData.page}</strong> of{' '}
                  <strong>{tasksData.total_pages}</strong> ({tasksData.total} total tasks)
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

        {/* Member Management Section */}
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center gap-2">
              <Users className="h-5 w-5 text-indigo-600" />
              <h2 className="text-lg font-semibold text-slate-900">
                Members ({members.length})
              </h2>
            </div>

            <AlertBanner
              type={memberAlert.type}
              message={memberAlert.message}
              onClose={() => setMemberAlert({ type: 'error', message: '' })}
              className="mt-3"
            />

            {isOwner && (
              <form onSubmit={handleAddMember} className="mt-4 space-y-2">
                <label className="block text-xs font-medium text-slate-600">
                  Invite registered user by email
                </label>
                <div className="flex gap-2">
                  <input
                    type="email"
                    value={memberEmail}
                    onChange={(e) => setMemberEmail(e.target.value)}
                    placeholder="teammate@company.com"
                    className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                  />
                  <button
                    type="submit"
                    disabled={addingMember}
                    className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
                  >
                    <UserPlus className="h-4 w-4" />
                    Add
                  </button>
                </div>
              </form>
            )}

            <ul className="mt-5 divide-y divide-slate-100">
              {members.map((member) => (
                <li
                  key={member.id}
                  className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="truncate text-sm font-medium text-slate-900">
                        {member.name}
                      </p>
                      {member.is_owner && (
                        <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-semibold text-indigo-700">
                          Owner
                        </span>
                      )}
                    </div>
                    <p className="truncate text-xs text-slate-500">{member.email}</p>
                  </div>

                  {isOwner && (
                    <button
                      type="button"
                      disabled={member.is_owner}
                      onClick={() => handleRemoveMember(member)}
                      title={
                        member.is_owner
                          ? 'Project owner cannot be removed'
                          : `Remove ${member.name}`
                      }
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600 disabled:cursor-not-allowed disabled:opacity-30 disabled:hover:bg-transparent disabled:hover:text-slate-400"
                    >
                      <UserMinus className="h-4 w-4" />
                    </button>
                  )}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      <CreateProjectModal
        isOpen={isEditModalOpen}
        onClose={() => setIsEditModalOpen(false)}
        onSubmit={handleUpdateProject}
        initialData={project}
      />

      <CreateTaskModal
        isOpen={isCreateTaskOpen}
        onClose={() => setIsCreateTaskOpen(false)}
        onSubmit={handleCreateTask}
        members={members}
      />
    </div>
  )
}

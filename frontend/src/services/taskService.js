import api from './api'

export const taskService = {
  async listProjectTasks(projectId, params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined),
    )
    const { data } = await api.get(`/api/projects/${projectId}/tasks`, {
      params: cleanParams,
    })
    return data.data
  },

  async listGlobalTasks(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined),
    )
    const { data } = await api.get('/api/tasks', { params: cleanParams })
    return data.data
  },

  async getTask(taskId) {
    const { data } = await api.get(`/api/tasks/${taskId}`)
    return data.data
  },

  async createTask(projectId, payload) {
    const { data } = await api.post(`/api/projects/${projectId}/tasks`, payload)
    return data.data
  },

  async updateTask(taskId, payload) {
    const { data } = await api.patch(`/api/tasks/${taskId}`, payload)
    return data.data
  },

  async deleteTask(taskId) {
    const { data } = await api.delete(`/api/tasks/${taskId}`)
    return data
  },
}

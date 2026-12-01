import api from './api'

export const projectService = {
  async listProjects() {
    const { data } = await api.get('/api/projects')
    return data.data
  },

  async getProject(projectId) {
    const { data } = await api.get(`/api/projects/${projectId}`)
    return data.data
  },

  async createProject(payload) {
    const { data } = await api.post('/api/projects', payload)
    return data.data
  },

  async updateProject(projectId, payload) {
    const { data } = await api.put(`/api/projects/${projectId}`, payload)
    return data.data
  },

  async deleteProject(projectId) {
    const { data } = await api.delete(`/api/projects/${projectId}`)
    return data
  },

  async listMembers(projectId) {
    const { data } = await api.get(`/api/projects/${projectId}/members`)
    return data.data
  },

  async addMember(projectId, payload) {
    const { data } = await api.post(`/api/projects/${projectId}/members`, payload)
    return data.data
  },

  async removeMember(projectId, userId) {
    const { data } = await api.delete(`/api/projects/${projectId}/members/${userId}`)
    return data
  },
}

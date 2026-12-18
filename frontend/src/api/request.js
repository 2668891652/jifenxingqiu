import axios from 'axios'
import { showToast } from '../utils/toast'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 15000
})

request.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

request.interceptors.response.use(
  (response) => {
    const body = response.data
    if (body && typeof body === 'object' && 'code' in body) {
      if (body.code === 0) return body.data
      showToast(body.message || '请求失败', 'error')
      return Promise.reject(new Error(body.message || '请求失败'))
    }
    return body
  },
  (error) => {
    const status = error.response?.status
    const message =
      error.response?.data?.message ||
      error.response?.data?.detail ||
      error.message ||
      '网络异常，请稍后重试'

    if (status === 401) {
      localStorage.removeItem('token')
      showToast(message || '请先登录', 'error')
      if (!window.location.pathname.startsWith('/login')) {
        const redirect = window.location.pathname + window.location.search
        window.location.href = `/login?redirect=${encodeURIComponent(redirect)}`
      }
    } else {
      showToast(message, 'error')
    }
    return Promise.reject(error)
  }
)

export default request

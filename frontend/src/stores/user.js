import { defineStore } from 'pinia'
import { getMe, login as apiLogin, register as apiRegister } from '../api'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: null
  }),
  getters: {
    isLogin: (state) => Boolean(state.token)
  },
  actions: {
    setAuth(data) {
      this.token = data.token
      this.user = data.user
      localStorage.setItem('token', data.token)
    },
    async login(payload) {
      const data = await apiLogin(payload)
      this.setAuth(data)
      return data.user
    },
    async register(payload) {
      const data = await apiRegister(payload)
      this.setAuth(data)
      return data.user
    },
    async fetchMe() {
      const user = await getMe()
      this.user = user
      return user
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
    }
  }
})

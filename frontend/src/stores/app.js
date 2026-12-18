import { defineStore } from 'pinia'

export const useAppStore = defineStore('app', {
  state: () => ({
    theme: localStorage.getItem('theme') || 'red'
  }),
  actions: {
    setTheme(theme) {
      this.theme = theme
      localStorage.setItem('theme', theme)
      document.documentElement.dataset.theme = theme
    },
    toggleTheme() {
      this.setTheme(this.theme === 'red' ? 'blue' : 'red')
    }
  }
})

import { showToast } from './toast'

export function ensureIdentity(userStore, router) {
  if (userStore.user?.identity_verified) return true
  showToast('请先完成身份认证', 'error')
  router.push('/settings')
  return false
}

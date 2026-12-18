export const USER_LEVELS = [
  { value: 'normal', label: '普通用户' },
  { value: 'trial', label: '体验用户' },
  { value: 'vip', label: 'VIP用户' },
  { value: 'svip', label: 'SVIP用户' }
]

export function levelLabel(value) {
  return USER_LEVELS.find((item) => item.value === value)?.label || '普通用户'
}

export function levelClass(value) {
  const valid = USER_LEVELS.some((item) => item.value === value) ? value : 'normal'
  return `level-${valid}`
}

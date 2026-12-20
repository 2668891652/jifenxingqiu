const kindMeta = {
  register_gift: { label: '注册赠送', icon: '🎁' },
  task_spend: { label: '认购支出', icon: '📉' },
  task_reward: { label: '任务收益', icon: '📈' },
  principal_back: { label: '历史本金返还', icon: '↩️' },
  sign_in: { label: '历史签到', icon: '📅' },
  mall_spend: { label: '积分兑换', icon: '🛍️' },
  admin_adjust: { label: '后台调整', icon: '⚙️' },
  recharge: { label: '充值', icon: '💳' },
  withdraw: { label: '提现', icon: '🏧' },
  transfer_out: { label: '转赠支出', icon: '📤' },
  transfer_in: { label: '转赠收入', icon: '📥' },
  team_commission: { label: '团队奖励', icon: '🤝' },
  svip_privilege: { label: 'SVIP特权奖励', icon: '👑' }
}

export function kindLabel(kind) {
  return kindMeta[kind]?.label || kind
}

export function kindIcon(kind) {
  return kindMeta[kind]?.icon || '•'
}

export function formatPoints(value, digits = null) {
  const num = Number(value || 0)
  if (digits === null) {
    return num.toLocaleString('zh-CN', { maximumFractionDigits: 2 })
  }
  return num.toLocaleString('zh-CN', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits
  })
}

export function formatRate(rate) {
  return `${(Number(rate || 0) * 100).toFixed(2)}%`
}

export function formatDate(value, withTime = false) {
  if (!value) return '-'
  let text = String(value)
  if (!/[zZ]|[+-]\d\d:\d\d$/.test(text)) text += 'Z'
  const date = new Date(text)
  if (Number.isNaN(date.getTime())) return String(value)
  const pad = (n) => String(n).padStart(2, '0')
  const base = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
  if (!withTime) return base
  return `${base} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

export function maskPhone(phone) {
  const text = String(phone || '')
  if (text.length < 7) return text
  return `${text.slice(0, 3)}****${text.slice(-4)}`
}

export function maskEmail(email) {
  const text = String(email || '')
  const at = text.indexOf('@')
  if (at <= 0) return text
  const local = text.slice(0, at)
  const visible = local.length > 2 ? local.slice(0, 2) : local.slice(0, 1)
  return `${visible}***${text.slice(at)}`
}

export function isImageCover(value) {
  const text = String(value || '').trim()
  return (
    text.startsWith('data:image/') ||
    text.startsWith('http://') ||
    text.startsWith('https://') ||
    text.startsWith('/')
  )
}

export const orderStatusText = {
  running: '运行中',
  settled: '已结算',
  cancelled: '已撤销'
}

export const rewardKindText = {
  daily: '24小时收益',
  principal: '历史本金返还'
}

export const rewardStatusText = {
  pending: '待入账',
  credited: '已入账',
  cancelled: '已取消'
}

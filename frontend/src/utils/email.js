export const EMAIL_RE = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/

export const MAINSTREAM_EMAIL_DOMAINS = new Set([
  'qq.com',
  'foxmail.com',
  'vip.qq.com',
  '163.com',
  '126.com',
  'yeah.net',
  '188.com',
  'vip.163.com',
  'vip.126.com',
  'sina.com',
  'sina.cn',
  'vip.sina.com',
  'sohu.com',
  '139.com',
  '189.cn',
  '21cn.com',
  'tom.com',
  'aliyun.com',
  'wo.cn',
  'gmail.com',
  'outlook.com',
  'hotmail.com',
  'live.com',
  'msn.com',
  'icloud.com',
  'me.com',
  'mac.com',
  'yahoo.com',
  'yahoo.cn',
  'yahoo.com.cn',
  'proton.me',
  'protonmail.com'
])

export const MAINSTREAM_EMAIL_ERROR =
  '仅支持主流邮箱，请使用 QQ、163、126、Gmail、Outlook 等常用邮箱'

export function normalizeEmail(value) {
  return String(value || '').trim().toLowerCase()
}

export function isValidEmail(value) {
  return EMAIL_RE.test(normalizeEmail(value))
}

export function isMainstreamEmail(value) {
  const email = normalizeEmail(value)
  if (!EMAIL_RE.test(email)) return false
  return MAINSTREAM_EMAIL_DOMAINS.has(email.split('@').pop())
}

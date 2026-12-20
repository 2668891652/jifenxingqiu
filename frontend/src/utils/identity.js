import { showToast } from './toast'

const ID_PROVINCE_CODES = new Set([
  '11', '12', '13', '14', '15',
  '21', '22', '23',
  '31', '32', '33', '34', '35', '36', '37',
  '41', '42', '43', '44', '45', '46',
  '50', '51', '52', '53', '54',
  '61', '62', '63', '64', '65',
  '71', '81', '82', '91'
])
const ID_WEIGHTS = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
const ID_CHECK_CODES = '10X98765432'
const NAME_RE = /^[\u4e00-\u9fa5A-Za-z· ]+$/

export function validateIdentityInfo(realName, idNumber) {
  const name = String(realName || '').trim()
  const compact = name.replace(/[· ]/g, '')
  if (
    name.length > 30 ||
    compact.length < 2 ||
    !NAME_RE.test(name) ||
    /^[· ]|[· ]$/.test(name) ||
    name.includes('··')
  ) {
    return {
      ok: false,
      message: '请输入正确的姓名（2-30 位中文或英文，不能包含数字或符号）'
    }
  }

  const number = String(idNumber || '').trim().toUpperCase()
  if (!/^[1-9]\d{16}[\dX]$/.test(number)) {
    return { ok: false, message: '请输入正确的 18 位身份证号' }
  }
  if (!ID_PROVINCE_CODES.has(number.slice(0, 2))) {
    return { ok: false, message: '身份证号地区码不正确' }
  }
  const year = Number(number.slice(6, 10))
  const month = Number(number.slice(10, 12))
  const day = Number(number.slice(12, 14))
  const birth = new Date(year, month - 1, day)
  const today = new Date()
  if (
    year < 1900 ||
    birth.getFullYear() !== year ||
    birth.getMonth() !== month - 1 ||
    birth.getDate() !== day ||
    birth > today
  ) {
    return { ok: false, message: '身份证号中的出生日期不正确' }
  }
  const total = ID_WEIGHTS.reduce(
    (sum, weight, index) => sum + Number(number[index]) * weight,
    0
  )
  if (number[17] !== ID_CHECK_CODES[total % 11]) {
    return { ok: false, message: '身份证号校验位不正确' }
  }
  return { ok: true, message: '', name, number }
}

export function ensureIdentity(userStore, router) {
  if (userStore.user?.identity_verified) return true
  showToast('请先完成身份认证', 'error')
  router.push('/settings')
  return false
}

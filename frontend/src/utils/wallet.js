export const MIN_RECHARGE_AMOUNT = 0.01
export const MIN_WITHDRAW_TRANSFER_AMOUNT = 1
export const QUICK_AMOUNTS = [100, 500, 1000, 5000]

export const WALLET_ACTION_TITLES = {
  recharge: '充值申请',
  withdraw: '提现申请',
  transfer: '转赠'
}

export const WALLET_ACTION_AMOUNT_LABELS = {
  recharge: '充值积分',
  withdraw: '提现积分',
  transfer: '转赠积分'
}

export const WALLET_ACTION_SUBMIT_LABELS = {
  recharge: '提交充值申请',
  withdraw: '提交提现申请',
  transfer: '确认转赠'
}

const WALLET_REQUEST_STATUS_LABELS = {
  pending: '审核中',
  approved: '已通过',
  rejected: '已拒绝'
}

export function walletActionTitle(type) {
  return WALLET_ACTION_TITLES[type] || ''
}

export function walletActionAmountLabel(type) {
  return WALLET_ACTION_AMOUNT_LABELS[type] || '积分数量'
}

export function walletActionSubmitLabel(type, saving) {
  if (saving) return '处理中...'
  return WALLET_ACTION_SUBMIT_LABELS[type] || '确认'
}

export function walletRequestStatusLabel(status) {
  return WALLET_REQUEST_STATUS_LABELS[status] || status
}

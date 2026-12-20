<template>
  <AdminModal :title="actionTitle" @close="closeAction">
    <form @submit.prevent="submitAction">
      <div v-if="type === 'transfer'" class="field">
        <label for="wallet-transfer-target">对方用户ID或邮箱</label>
        <input
          id="wallet-transfer-target"
          v-model.trim="actionForm.target"
          class="input"
          maxlength="254"
          placeholder="如 514567 或 friend@example.com"
        />
        <span class="field-help">对方可在“我的”页面查看自己的用户ID；也可以直接填注册邮箱。</span>
      </div>
      <div
        v-if="type === 'recharge' && wallet?.recharge_prompt"
        class="recharge-prompt"
        role="button"
        tabindex="0"
        @click="copyRechargePrompt"
        @keydown.enter.prevent="copyRechargePrompt"
      >
        <div class="recharge-prompt-head">
          <strong>充值提示</strong>
          <span class="copy-badge">点击复制</span>
        </div>
        <p>{{ wallet.recharge_prompt }}</p>
      </div>
      <div class="field">
        <label for="wallet-action-amount">{{ amountLabel }}</label>
        <input
          id="wallet-action-amount"
          v-model="actionForm.amount"
          class="input"
          type="number"
          :min="type === 'recharge' ? MIN_RECHARGE_AMOUNT : MIN_WITHDRAW_TRANSFER_AMOUNT"
          step="0.01"
          inputmode="numeric"
          placeholder="请输入积分数量"
        />
        <span class="field-help">最多支持两位小数；转赠和提现 1 个起。</span>
        <div class="quick-amounts">
          <button
            v-for="value in QUICK_AMOUNTS"
            :key="value"
            class="chip"
            type="button"
            @click="setQuickAmount(value)"
          >
            {{ value }}
          </button>
          <button
            v-if="type === 'withdraw' && availableToWithdraw > 0"
            class="chip"
            type="button"
            @click="fillAll"
          >
            全部
          </button>
        </div>
      </div>
      <div v-if="type === 'recharge'" class="field">
        <label>充值凭证 <span class="required-mark">*</span></label>
        <div class="proof-picker">
          <button class="proof-preview" type="button" @click="pickProof">
            <img v-if="proofPreview" :src="proofPreview" alt="充值凭证预览" />
            <span v-else>＋<br />上传凭证</span>
          </button>
          <div class="proof-info">
            <button class="btn btn-ghost btn-small proof-button" type="button" @click="pickProof">
              {{ proofPreview ? '更换图片' : '选择图片' }}
            </button>
            <span class="field-help">请上传充值转账截图，支持 JPG / PNG / WebP，会自动压缩。</span>
            <button
              v-if="proofPreview"
              class="link-button"
              type="button"
              @click="clearProof"
            >
              移除凭证
            </button>
          </div>
        </div>
        <input
          ref="proofInput"
          class="file-input"
          type="file"
          accept="image/png,image/jpeg,image/webp"
          @change="onProofChange"
        />
      </div>
      <div v-if="type !== 'recharge'" class="field">
        <label for="wallet-pay-password">支付密码</label>
        <input
          id="wallet-pay-password"
          v-model.trim="actionForm.pay_password"
          class="input"
          type="password"
          inputmode="numeric"
          maxlength="6"
          autocomplete="off"
          placeholder="请输入 6 位支付密码"
        />
        <span class="field-help">6 位数字；可在“个人资料与安全”中设置或修改。</span>
      </div>
      <div v-if="type === 'withdraw' || type === 'transfer'" class="field">
        <label for="wallet-action-remark">
          {{ type === 'withdraw' ? '提现备注' : '转赠备注（选填）' }}
        </label>
        <textarea
          v-if="type === 'withdraw'"
          id="wallet-action-remark"
          v-model.trim="actionForm.remark"
          class="input textarea"
          rows="2"
          maxlength="200"
          placeholder="请输入您的bsc链地址"
        />
        <input
          v-else
          id="wallet-action-remark"
          v-model.trim="actionForm.remark"
          class="input"
          maxlength="100"
          placeholder="留一句备注"
        />
      </div>
      <p class="muted action-balance">
        当前可用积分：{{ formatPoints(wallet?.points) }}
      </p>
      <p class="muted action-note">
        <template v-if="type === 'recharge'">
          提交后进入管理员审核，审核通过后积分到账。
        </template>
        <template v-else-if="type === 'withdraw'">
          提交后进入管理员审核，审核通过后扣减积分；需要支付密码。
        </template>
        <template v-else>
          转赠：按用户ID或邮箱转给状态正常的注册用户，双方都会生成流水；不能转给自己。
        </template>
      </p>
      <div class="form-actions">
        <button class="btn btn-ghost" type="button" :disabled="actionSaving" @click="closeAction">
          取消
        </button>
        <button class="btn" type="submit" :disabled="actionSaving">
          {{ actionSubmitLabel }}
        </button>
      </div>
    </form>
  </AdminModal>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { rechargeWallet, transferWallet, withdrawWallet } from '../api'
import AdminModal from './AdminModal.vue'
import { copyText } from '../utils/clipboard'
import { isValidEmail } from '../utils/email'
import { formatPoints } from '../utils/format'
import { showToast } from '../utils/toast'
import {
  MIN_RECHARGE_AMOUNT,
  MIN_WITHDRAW_TRANSFER_AMOUNT,
  QUICK_AMOUNTS,
  walletActionAmountLabel,
  walletActionSubmitLabel,
  walletActionTitle
} from '../utils/wallet'

const props = defineProps({
  type: { type: String, required: true },
  wallet: { type: Object, default: null },
  availableToWithdraw: { type: Number, default: 0 }
})
const emit = defineEmits(['close', 'submitted'])

const actionForm = reactive({ amount: '', target: '', remark: '', pay_password: '' })
const actionSaving = ref(false)
const proofPreview = ref('')
const proofInput = ref(null)

const actionTitle = computed(() => walletActionTitle(props.type))
const amountLabel = computed(() => walletActionAmountLabel(props.type))
const actionSubmitLabel = computed(() => walletActionSubmitLabel(props.type, actionSaving.value))

function closeAction() {
  if (actionSaving.value) return
  emit('close')
}

function setQuickAmount(value) {
  actionForm.amount = String(value)
}

function fillAll() {
  actionForm.amount = String(props.availableToWithdraw)
}

function pickProof() {
  proofInput.value?.click()
}

function clearProof() {
  proofPreview.value = ''
}

function onProofChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    showToast('仅支持 JPG / PNG / WebP 图片', 'error')
    return
  }
  if (file.size > 5 * 1024 * 1024) {
    showToast('图片不能超过 5MB', 'error')
    return
  }
  const reader = new FileReader()
  reader.onload = () => {
    const img = new Image()
    img.onload = () => {
      const canvas = document.createElement('canvas')
      const maxSide = 1200
      const scale = Math.min(1, maxSide / Math.max(img.width, img.height))
      canvas.width = Math.max(1, Math.round(img.width * scale))
      canvas.height = Math.max(1, Math.round(img.height * scale))
      const ctx = canvas.getContext('2d')
      if (!ctx) {
        showToast('图片处理失败', 'error')
        return
      }
      ctx.fillStyle = '#ffffff'
      ctx.fillRect(0, 0, canvas.width, canvas.height)
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      proofPreview.value = canvas.toDataURL('image/jpeg', 0.85)
    }
    img.onerror = () => showToast('图片读取失败', 'error')
    img.src = reader.result
  }
  reader.onerror = () => showToast('图片读取失败', 'error')
  reader.readAsDataURL(file)
}

async function copyRechargePrompt() {
  const text = props.wallet?.recharge_prompt
  if (!text) return
  const ok = await copyText(text)
  showToast(
    ok ? '充值提示已复制' : '复制失败，请手动复制',
    ok ? 'success' : 'error'
  )
}

async function submitAction() {
  if (actionSaving.value) return
  const type = props.type
  const amountText = String(actionForm.amount).trim()
  const amount = Number(amountText)
  if (!amountText || !Number.isFinite(amount) || amount <= 0) {
    showToast('请输入大于 0 的积分', 'error')
    return
  }
  if (!/^\d+(\.\d{1,2})?$/.test(amountText)) {
    showToast('积分最多保留两位小数', 'error')
    return
  }
  if (type === 'withdraw' && amount < MIN_WITHDRAW_TRANSFER_AMOUNT) {
    showToast('提现至少 1 个积分', 'error')
    return
  }
  if (type === 'transfer' && amount < MIN_WITHDRAW_TRANSFER_AMOUNT) {
    showToast('转赠至少 1 个积分', 'error')
    return
  }
  if (amount > 1_000_000) {
    showToast('单次操作最多 1,000,000 积分', 'error')
    return
  }
  if (type === 'withdraw' && amount > props.availableToWithdraw) {
    showToast('可用积分不足（含审核中的提现）', 'error')
    return
  }
  const target = actionForm.target.trim()
  if (type === 'transfer') {
    if (!target) {
      showToast('请输入对方用户ID或邮箱', 'error')
      return
    }
    if (!isValidEmail(target) && !/^\d{6,}$/.test(target)) {
      showToast('请输入正确的用户ID或邮箱', 'error')
      return
    }
  }
  if (type !== 'recharge' && !/^\d{6}$/.test(actionForm.pay_password)) {
    showToast('请输入 6 位支付密码', 'error')
    return
  }
  if (type === 'recharge' && !proofPreview.value) {
    showToast('请上传充值凭证图片', 'error')
    return
  }

  actionSaving.value = true
  try {
    if (type === 'recharge') {
      await rechargeWallet({ amount, proof_image: proofPreview.value })
      showToast('充值申请已提交，等待管理员审核', 'success')
    } else if (type === 'withdraw') {
      await withdrawWallet({
        amount,
        pay_password: actionForm.pay_password,
        remark: actionForm.remark.trim() || undefined
      })
      showToast('提现申请已提交，等待管理员审核', 'success')
    } else {
      const payload = {
        amount,
        remark: actionForm.remark || undefined,
        pay_password: actionForm.pay_password
      }
      if (target.includes('@')) payload.email = target.toLowerCase()
      else payload.uid = target
      const result = await transferWallet(payload)
      showToast(`已转赠 ${formatPoints(amount)} 积分给 ${result.recipient.nickname}`, 'success')
    }
    emit('submitted')
  } catch {
    // 拦截器已提示
  } finally {
    actionSaving.value = false
  }
}
</script>

<style scoped>
.quick-amounts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.quick-amounts .chip {
  padding: 5px 10px;
  font-size: 12px;
}

.action-balance {
  margin: 12px 0 0;
  font-size: 12px;
}

.action-note {
  margin: 8px 0 0;
  font-size: 12px;
  line-height: 1.6;
}

.recharge-prompt {
  margin-bottom: 12px;
  padding: 10px 12px;
  border: 1px dashed var(--primary);
  border-radius: 12px;
  background: var(--primary-soft);
  cursor: pointer;
  user-select: none;
}

.recharge-prompt:active {
  opacity: 0.85;
}

.recharge-prompt-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 12px;
}

.copy-badge {
  padding: 2px 8px;
  border-radius: 999px;
  background: var(--primary);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
}

.recharge-prompt p {
  margin: 0;
  color: var(--text);
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.required-mark {
  color: #e5484d;
}

.proof-picker {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.proof-preview {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 92px;
  height: 92px;
  padding: 0;
  overflow: hidden;
  border: 1px dashed var(--border);
  border-radius: 14px;
  background: var(--bg);
  color: var(--muted);
  font-size: 12px;
  line-height: 1.5;
  cursor: pointer;
}

.proof-preview img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.proof-info {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
}

.proof-button {
  width: auto;
  min-height: 34px;
  padding: 6px 12px;
  font-size: 12px;
}

.link-button {
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--primary);
  font-size: 12px;
  cursor: pointer;
}

.file-input {
  display: none;
}
</style>

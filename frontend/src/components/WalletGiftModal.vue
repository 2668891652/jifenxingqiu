<template>
  <AdminModal title="使用星球碎片赠送体验计划" @close="closeGiftModal">
    <div v-if="giftLoading" class="loading">加载中...</div>
    <form v-else @submit.prevent="submitGift">
      <p class="muted gift-tip">
        每次消耗 {{ giftOptions.cost }} 个星球碎片，只能赠送给已完成身份认证的直推下级。赠送后对方持有选中的体验计划，不扣除对方积分，也不额外赠送碎片。
      </p>
      <div class="field">
        <label for="fragment-recipient">直推下级</label>
        <select
          id="fragment-recipient"
          v-model="giftForm.recipient_uid"
          class="input"
          :disabled="!verifiedGiftRecipients.length"
        >
          <option value="">请选择直推下级</option>
          <option
            v-for="recipient in giftOptions.recipients"
            :key="recipient.uid"
            :value="recipient.uid"
            :disabled="!recipient.identity_verified"
          >
            {{ recipient.nickname }}（ID {{ recipient.uid }} · {{ maskEmail(recipient.email) }}）{{ recipient.identity_verified ? '' : ' · 未认证，不可赠送' }}
          </option>
        </select>
        <span v-if="!giftOptions.recipients.length" class="field-help">
          暂无直推下级，先邀请好友注册。
        </span>
        <span v-else-if="!verifiedGiftRecipients.length" class="field-help">
          直推下级都还未完成身份认证，对方完成认证后才能赠送体验计划。
        </span>
        <span v-else class="field-help">
          仅已完成身份认证的直推下级可以接收体验计划。
        </span>
      </div>
      <div class="field">
        <label for="fragment-plan">体验计划</label>
        <select
          id="fragment-plan"
          v-model="giftForm.task_id"
          class="input"
          :disabled="!giftOptions.plans.length"
        >
          <option value="">请选择体验计划</option>
          <option
            v-for="plan in giftOptions.plans"
            :key="plan.id"
            :value="plan.id"
          >
            {{ plan.title }}（{{ plan.cycle_days }} 天 / 单份 {{ formatPoints(plan.unit_points) }} 积分 / 最少 {{ plan.min_units }} 份）
          </option>
        </select>
        <span v-if="!giftOptions.plans.length" class="field-help">
          暂无上架的体验计划。
        </span>
      </div>
      <p class="muted action-balance">
        当前星球碎片 {{ wallet?.fragments ?? 0 }}；赠送后剩余
        {{ Math.max(0, Number(wallet?.fragments || 0) - Number(giftOptions.cost || 1)) }}
      </p>
      <div class="form-actions">
        <button
          class="btn btn-ghost"
          type="button"
          :disabled="giftSaving"
          @click="closeGiftModal"
        >
          取消
        </button>
        <button
          class="btn"
          type="submit"
          :disabled="giftSaving || !giftForm.recipient_uid || !giftForm.task_id"
        >
          {{ giftSaving ? '赠送中...' : `确认赠送（消耗 ${giftOptions.cost || 1} 碎片）` }}
        </button>
      </div>
    </form>
  </AdminModal>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { getFragmentGiftOptions, giftExperiencePlan } from '../api'
import AdminModal from './AdminModal.vue'
import { useUserStore } from '../stores/user'
import { formatPoints, maskEmail } from '../utils/format'
import { showToast } from '../utils/toast'

const props = defineProps({
  wallet: { type: Object, default: null }
})
const emit = defineEmits(['close', 'gifted'])

const userStore = useUserStore()
const giftLoading = ref(true)
const giftSaving = ref(false)
const giftOptions = reactive({ cost: 1, fragments: 0, recipients: [], plans: [] })
const giftForm = reactive({ recipient_uid: '', task_id: '' })
const verifiedGiftRecipients = computed(() =>
  (giftOptions.recipients || []).filter((recipient) => recipient.identity_verified)
)

function closeGiftModal() {
  if (giftSaving.value) return
  emit('close')
}

async function submitGift() {
  if (giftSaving.value) return
  if (!giftForm.recipient_uid || !giftForm.task_id) {
    showToast('请选择直推下级和体验计划', 'error')
    return
  }
  const recipient = (giftOptions.recipients || []).find(
    (item) => item.uid === giftForm.recipient_uid
  )
  if (!recipient || !recipient.identity_verified) {
    showToast('对方尚未完成身份认证，无法接收体验计划', 'error')
    return
  }
  giftSaving.value = true
  try {
    const result = await giftExperiencePlan({
      recipient_uid: giftForm.recipient_uid,
      task_id: Number(giftForm.task_id)
    })
    showToast(`已向 ${result.recipient.nickname} 赠送体验计划`, 'success')
    if (userStore.user) userStore.user.fragments = result.fragments
    emit('gifted', result)
  } catch {
    // 拦截器已提示
  } finally {
    giftSaving.value = false
  }
}

onMounted(async () => {
  Object.assign(giftOptions, {
    cost: 1,
    fragments: Number(props.wallet?.fragments || 0),
    recipients: [],
    plans: []
  })
  try {
    const data = await getFragmentGiftOptions()
    Object.assign(giftOptions, data)
    if (data.recipients?.length) giftForm.recipient_uid = data.recipients[0].uid
    if (data.plans?.length) giftForm.task_id = data.plans[0].id
  } catch {
    // 拦截器已提示
  } finally {
    giftLoading.value = false
  }
})
</script>

<style scoped>
.gift-tip {
  margin: 0 0 12px;
  font-size: 12px;
  line-height: 1.6;
}

.action-balance {
  margin: 12px 0 0;
  font-size: 12px;
}
</style>

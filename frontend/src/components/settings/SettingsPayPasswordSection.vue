<template>
  <section class="card settings-card">
    <div class="security-head">
      <h3>支付密码</h3>
      <span class="status-pill" :class="{ on: hasPayPassword }">
        {{ hasPayPassword ? '已设置' : '未设置' }}
      </span>
    </div>
    <p class="muted section-tip">6 位数字，用于提现和转赠时的安全验证。</p>
    <form @submit.prevent="submitPayPassword">
      <div v-if="hasPayPassword" class="field">
        <label for="pay-old-password">原支付密码</label>
        <input
          id="pay-old-password"
          v-model.trim="payPwd.old_password"
          class="input"
          type="password"
          inputmode="numeric"
          maxlength="6"
          autocomplete="off"
          placeholder="请输入原支付密码"
        />
      </div>
      <div class="field">
        <label for="pay-new-password">{{ hasPayPassword ? '新支付密码' : '设置支付密码' }}</label>
        <input
          id="pay-new-password"
          v-model.trim="payPwd.new_password"
          class="input"
          type="password"
          inputmode="numeric"
          maxlength="6"
          autocomplete="off"
          placeholder="6 位数字"
        />
      </div>
      <div class="field">
        <label for="pay-confirm-password">确认支付密码</label>
        <input
          id="pay-confirm-password"
          v-model.trim="payPwd.confirm"
          class="input"
          type="password"
          inputmode="numeric"
          maxlength="6"
          autocomplete="off"
          placeholder="再次输入"
        />
      </div>
      <button class="btn" type="submit" :disabled="paySaving">
        {{ paySaving ? '提交中...' : hasPayPassword ? '修改支付密码' : '设置支付密码' }}
      </button>
    </form>
  </section>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { setPaymentPassword } from '../../api'
import { useUserStore } from '../../stores/user'
import { showToast } from '../../utils/toast'

const userStore = useUserStore()
const hasPayPassword = computed(() => Boolean(userStore.user?.has_pay_password))
const payPwd = reactive({ old_password: '', new_password: '', confirm: '' })
const paySaving = ref(false)

async function submitPayPassword() {
  if (paySaving.value) return
  const wasSet = hasPayPassword.value
  const oldPassword = payPwd.old_password.trim()
  const newPassword = payPwd.new_password.trim()
  const confirm = payPwd.confirm.trim()
  if (wasSet && !/^\d{6}$/.test(oldPassword)) {
    showToast('请输入 6 位原支付密码', 'error')
    return
  }
  if (!/^\d{6}$/.test(newPassword)) {
    showToast('支付密码必须为 6 位数字', 'error')
    return
  }
  if (newPassword !== confirm) {
    showToast('两次输入的支付密码不一致', 'error')
    return
  }
  if (wasSet && newPassword === oldPassword) {
    showToast('新支付密码不能与原支付密码相同', 'error')
    return
  }
  paySaving.value = true
  try {
    const payload = { new_password: newPassword }
    if (wasSet) payload.old_password = oldPassword
    const updated = await setPaymentPassword(payload)
    userStore.user = updated
    payPwd.old_password = ''
    payPwd.new_password = ''
    payPwd.confirm = ''
    showToast(wasSet ? '支付密码已修改' : '支付密码已设置', 'success')
  } catch {
    // 拦截器已提示
  } finally {
    paySaving.value = false
  }
}
</script>

<style scoped>
.settings-card {
  margin-bottom: 12px;
  padding: 18px;
}

.settings-card h3 {
  margin: 0 0 10px;
  font-size: 16px;
}

.section-tip {
  margin: 0 0 12px;
  line-height: 1.6;
}

.security-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 6px;
}

.security-head h3 {
  margin: 0;
}

.status-pill {
  padding: 2px 8px;
  border-radius: 999px;
  background: #f1f3f7;
  color: var(--muted);
  font-size: 11px;
  font-weight: 600;
}

.status-pill.on {
  background: #e6f7f0;
  color: #0f9d76;
}
</style>

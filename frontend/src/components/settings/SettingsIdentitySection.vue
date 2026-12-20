<template>
  <section class="card settings-card">
    <div class="security-head">
      <h3>身份认证</h3>
      <span class="status-pill" :class="{ on: identityVerified }">
        {{ identityVerified ? '已认证' : '未认证' }}
      </span>
    </div>
    <p class="muted section-tip">
      填写姓名和 18 位身份证号，提交后立即完成认证；系统只保存脱敏证件号。
    </p>
    <div v-if="identityVerified" class="identity-info">
      <div>
        <span>姓名</span>
        <strong>{{ user?.identity_name || '—' }}</strong>
      </div>
      <div>
        <span>证件号</span>
        <strong>{{ user?.identity_number_masked || '—' }}</strong>
      </div>
      <div>
        <span>认证时间</span>
        <strong>{{ formatDate(user?.identity_verified_at, true) || '—' }}</strong>
      </div>
    </div>
    <form v-else @submit.prevent="submitIdentity">
      <div class="field">
        <label for="identity-name">姓名</label>
        <input
          id="identity-name"
          v-model.trim="identityForm.real_name"
          class="input"
          maxlength="30"
          placeholder="例如：张三"
        />
      </div>
      <div class="field">
        <label for="identity-number">身份证号</label>
        <input
          id="identity-number"
          v-model.trim="identityForm.id_number"
          class="input"
          maxlength="18"
          autocomplete="off"
          placeholder="18 位身份证号，例如 110101199001011237"
        />
        <span class="field-help">请填写正确的姓名和 18 位身份证号（含出生日期与校验位）；提交后立即显示“已认证”。</span>
      </div>
      <button class="btn" type="submit" :disabled="identitySaving">
        {{ identitySaving ? '认证中...' : '提交认证' }}
      </button>
    </form>
  </section>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { verifyIdentity } from '../../api'
import { useUserStore } from '../../stores/user'
import { formatDate } from '../../utils/format'
import { validateIdentityInfo } from '../../utils/identity'
import { showToast } from '../../utils/toast'

const userStore = useUserStore()
const user = computed(() => userStore.user)
const identityVerified = computed(() => Boolean(user.value?.identity_verified))
const identityForm = reactive({ real_name: '', id_number: '' })
const identitySaving = ref(false)

async function submitIdentity() {
  if (identitySaving.value) return
  const check = validateIdentityInfo(identityForm.real_name, identityForm.id_number)
  if (!check.ok) {
    showToast(check.message, 'error')
    return
  }
  identitySaving.value = true
  try {
    const updated = await verifyIdentity({
      real_name: check.name,
      id_number: check.number
    })
    userStore.user = updated
    showToast('身份认证完成', 'success')
  } catch {
    // 拦截器已提示
  } finally {
    identitySaving.value = false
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

.identity-info {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 16px;
  margin-top: 10px;
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--bg);
  font-size: 12px;
}

.identity-info div {
  display: flex;
  align-items: center;
  gap: 4px;
}

.identity-info span {
  color: var(--muted);
}

.identity-info strong {
  font-weight: 600;
}
</style>

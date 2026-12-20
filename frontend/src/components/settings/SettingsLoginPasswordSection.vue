<template>
  <section class="card settings-card">
    <h3>登录密码</h3>
    <p class="muted section-tip">
      修改成功后，下次登录请使用新密码；需要先获取发送到当前邮箱的验证码。
    </p>
    <form @submit.prevent="submitLoginPassword">
      <div class="field">
        <label for="login-old-password">原密码</label>
        <input
          id="login-old-password"
          v-model="loginPwd.old_password"
          class="input"
          type="password"
          autocomplete="current-password"
          placeholder="请输入原登录密码"
        />
      </div>
      <div class="field">
        <label for="login-email-code">邮箱验证码</label>
        <div class="code-row">
          <input
            id="login-email-code"
            v-model.trim="loginPwd.email_code"
            class="input"
            inputmode="numeric"
            maxlength="6"
            autocomplete="one-time-code"
            placeholder="发送到当前邮箱的 6 位验证码"
          />
          <button
            class="btn btn-ghost code-button"
            type="button"
            :disabled="codeSending || codeSeconds > 0 || loginSaving"
            @click="sendLoginCode"
          >
            {{
              codeSending
                ? '发送中...'
                : codeSeconds > 0
                  ? `${codeSeconds}s 后重发`
                  : '获取验证码'
            }}
          </button>
        </div>
        <span class="field-help">
          验证码会发送到当前邮箱 {{ maskEmail(user?.email) }}，10 分钟内有效。
        </span>
        <span v-if="loginDevCode" class="field-help dev-code">
          开发模式验证码：{{ loginDevCode }}（已自动填入）
        </span>
      </div>
      <div class="field">
        <label for="login-new-password">新密码</label>
        <input
          id="login-new-password"
          v-model="loginPwd.new_password"
          class="input"
          type="password"
          autocomplete="new-password"
          placeholder="至少 6 位"
        />
      </div>
      <div class="field">
        <label for="login-confirm-password">确认新密码</label>
        <input
          id="login-confirm-password"
          v-model="loginPwd.confirm"
          class="input"
          type="password"
          autocomplete="new-password"
          placeholder="再次输入新密码"
        />
      </div>
      <button class="btn" type="submit" :disabled="loginSaving">
        {{ loginSaving ? '提交中...' : '修改登录密码' }}
      </button>
    </form>
  </section>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { changePassword, sendChangePasswordCode } from '../../api'
import { useEmailCode } from '../../composables/useEmailCode'
import { useUserStore } from '../../stores/user'
import { maskEmail } from '../../utils/format'
import { showToast } from '../../utils/toast'

const userStore = useUserStore()
const user = computed(() => userStore.user)

const loginPwd = reactive({
  old_password: '',
  email_code: '',
  new_password: '',
  confirm: ''
})
const loginDevCode = ref('')
const loginSaving = ref(false)
const {
  sending: codeSending,
  seconds: codeSeconds,
  send: sendLoginCode
} = useEmailCode({
  getEmail: () => userStore.user?.email || '',
  sendRequest: () => sendChangePasswordCode(),
  onCode: (code) => {
    loginPwd.email_code = code
    loginDevCode.value = code
  }
})

async function submitLoginPassword() {
  if (loginSaving.value) return
  const { old_password, new_password, confirm } = loginPwd
  if (!old_password) {
    showToast('请输入原密码', 'error')
    return
  }
  if (!/^\d{6}$/.test(loginPwd.email_code.trim())) {
    showToast('请输入 6 位邮箱验证码', 'error')
    return
  }
  if (new_password.length < 6) {
    showToast('新密码至少 6 位', 'error')
    return
  }
  if (new_password !== confirm) {
    showToast('两次输入的新密码不一致', 'error')
    return
  }
  if (new_password === old_password) {
    showToast('新密码不能与原密码相同', 'error')
    return
  }
  loginSaving.value = true
  try {
    await changePassword({
      old_password,
      new_password,
      email_code: loginPwd.email_code.trim()
    })
    loginPwd.old_password = ''
    loginPwd.email_code = ''
    loginPwd.new_password = ''
    loginPwd.confirm = ''
    loginDevCode.value = ''
    showToast('登录密码已修改', 'success')
  } catch {
    // 拦截器已提示
  } finally {
    loginSaving.value = false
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

.code-row {
  display: flex;
  gap: 8px;
}

.code-row .input {
  flex: 1;
  min-width: 0;
}

.code-button {
  flex: 0 0 auto;
  width: auto;
  min-height: 44px;
  padding: 8px 12px;
  font-size: 12px;
  white-space: nowrap;
}

.dev-code {
  color: var(--primary);
}
</style>

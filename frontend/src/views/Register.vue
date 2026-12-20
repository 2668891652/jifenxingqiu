<template>
  <div class="auth-page">
    <header class="auth-top">
      <button class="back-button" type="button" aria-label="返回登录" @click="router.back()">‹</button>
    </header>

    <div class="auth-hero">
      <div class="auth-logo">🌱</div>
      <h1>创建账户</h1>
      <p>创建你的积分星球账户</p>
    </div>

    <form class="form-card auth-form" @submit.prevent="submit">
      <div class="field">
        <label for="reg-email">邮箱</label>
        <input
          id="reg-email"
          v-model.trim="form.email"
          class="input"
          type="email"
          maxlength="254"
          inputmode="email"
          placeholder="请输入主流邮箱，例如 yourname@qq.com"
          autocomplete="username"
        />
        <span class="field-help">仅支持 QQ、163、126、Gmail、Outlook、139、189、Sina 等主流邮箱。</span>
      </div>
      <div class="field">
        <label for="reg-code">邮箱验证码</label>
        <div class="code-row">
          <input
            id="reg-code"
            v-model.trim="form.email_code"
            class="input"
            inputmode="numeric"
            maxlength="6"
            placeholder="6 位验证码"
            autocomplete="one-time-code"
          />
          <button
            class="btn btn-ghost code-button"
            type="button"
            :disabled="codeSending || codeSeconds > 0"
            @click="sendCode"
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
        <span class="field-help">验证码用于注册验证，10 分钟内有效。</span>
        <span v-if="devCode" class="field-help dev-code">
          开发模式验证码：{{ devCode }}（已自动填入）
        </span>
      </div>
      <div class="field">
        <label for="reg-nickname">昵称（可选）</label>
        <input
          id="reg-nickname"
          v-model.trim="form.nickname"
          class="input"
          maxlength="20"
          placeholder="例如：小星"
        />
      </div>
      <div class="field">
        <label for="reg-invite">邀请码（必填）</label>
        <input
          id="reg-invite"
          v-model.trim="form.invite_code"
          class="input"
          maxlength="20"
          placeholder="请输入邀请人的邀请码"
          autocomplete="off"
        />
        <span v-if="inviteFromLink" class="field-help">已自动填入邀请码</span>
        <span v-else class="field-help">注册必须填写邀请人的邀请码</span>
      </div>
      <div class="field">
        <label for="reg-password">密码</label>
        <input
          id="reg-password"
          v-model="form.password"
          class="input"
          type="password"
          placeholder="至少 6 位，建议字母+数字"
          autocomplete="new-password"
        />
      </div>
      <div class="field">
        <label for="reg-confirm">确认密码</label>
        <input
          id="reg-confirm"
          v-model="form.confirm"
          class="input"
          type="password"
          placeholder="再输入一次密码"
          autocomplete="new-password"
        />
      </div>
      <button class="btn" type="submit" :disabled="loading">
        {{ loading ? '注册中...' : '注册并进入' }}
      </button>
      <div class="auth-switch">
        已有账户？
        <RouterLink class="link" to="/login">去登录</RouterLink>
      </div>
    </form>

  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { sendEmailCode } from '../api'
import { useEmailCode } from '../composables/useEmailCode'
import { useUserStore } from '../stores/user'
import {
  MAINSTREAM_EMAIL_ERROR,
  isMainstreamEmail,
  isValidEmail,
  normalizeEmail
} from '../utils/email'
import { showToast } from '../utils/toast'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const form = reactive({
  email: '',
  email_code: '',
  nickname: '',
  invite_code: '',
  password: '',
  confirm: ''
})
const loading = ref(false)
const inviteFromLink = ref(false)
const devCode = ref('')

const {
  sending: codeSending,
  seconds: codeSeconds,
  send: sendCodeRequest
} = useEmailCode({
  getEmail: () => form.email,
  sendRequest: (email) => sendEmailCode({ email, purpose: 'register' }),
  onCode: (code) => {
    form.email_code = code
    devCode.value = code
  }
})

onMounted(() => {
  const code = route.query.code
  if (typeof code === 'string' && code.trim()) {
    form.invite_code = code.trim().toUpperCase()
    inviteFromLink.value = true
  }
})

function validateEmail() {
  const email = normalizeEmail(form.email)
  if (!isValidEmail(email)) {
    showToast('请输入正确的邮箱', 'error')
    return ''
  }
  if (!isMainstreamEmail(email)) {
    showToast(MAINSTREAM_EMAIL_ERROR, 'error')
    return ''
  }
  return email
}

function sendCode() {
  if (!validateEmail()) return
  sendCodeRequest()
}

async function submit() {
  const email = validateEmail()
  if (!email) return
  if (!/^\d{6}$/.test(form.email_code.trim())) {
    showToast('请输入 6 位邮箱验证码', 'error')
    return
  }
  const inviteCode = form.invite_code.trim().toUpperCase()
  if (!inviteCode) {
    showToast('请输入邀请码', 'error')
    return
  }
  if (form.password.length < 6) {
    showToast('密码至少 6 位', 'error')
    return
  }
  if (form.password !== form.confirm) {
    showToast('两次输入的密码不一致', 'error')
    return
  }
  loading.value = true
  try {
    await userStore.register({
      email,
      password: form.password,
      nickname: form.nickname || undefined,
      invite_code: inviteCode,
      email_code: form.email_code.trim()
    })
    showToast('注册成功', 'success')
    router.replace('/')
  } catch {
    // 拦截器已经提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  padding: 14px 16px 32px;
  background:
    radial-gradient(circle at 80% 0%, var(--primary-soft), transparent 38%),
    var(--bg);
}

.auth-top {
  height: 40px;
}

.back-button {
  width: 38px;
  height: 38px;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--text);
  font-size: 30px;
  cursor: pointer;
}

.auth-hero {
  margin-bottom: 22px;
  text-align: center;
}

.auth-logo {
  display: grid;
  place-items: center;
  width: 68px;
  height: 68px;
  margin: 0 auto 12px;
  border-radius: 22px;
  background: linear-gradient(145deg, var(--primary), var(--primary-2));
  box-shadow: 0 14px 30px color-mix(in srgb, var(--primary) 28%, transparent);
  font-size: 34px;
}

.auth-hero h1 {
  margin: 0;
  font-size: 26px;
  letter-spacing: -0.03em;
}

.auth-hero p {
  margin: 8px 0 0;
  color: var(--muted);
  font-size: 13px;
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

.auth-switch {
  margin-top: 16px;
  color: var(--muted);
  font-size: 13px;
  text-align: center;
}

</style>

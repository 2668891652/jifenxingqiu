<template>
  <div class="auth-page">
    <div class="auth-hero">
      <div class="auth-logo">🪐</div>
      <h1>积分星球</h1>
      <p>登录你的积分星球账户</p>
    </div>

    <form class="form-card auth-form" @submit.prevent="submit">
      <div class="field">
        <label for="login-email">邮箱</label>
        <input
          id="login-email"
          v-model.trim="form.email"
          class="input"
          type="email"
          maxlength="254"
          inputmode="email"
          placeholder="请输入注册邮箱"
          autocomplete="username"
        />
      </div>
      <div class="field">
        <label for="login-code">邮箱验证码</label>
        <div class="code-row">
          <input
            id="login-code"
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
        <span class="field-help">验证码用于登录验证，10 分钟内有效。</span>
        <span v-if="devCode" class="field-help dev-code">
          开发模式验证码：{{ devCode }}（已自动填入）
        </span>
      </div>
      <div class="field">
        <label for="login-password">密码</label>
        <input
          id="login-password"
          v-model="form.password"
          class="input"
          type="password"
          placeholder="请输入密码"
          autocomplete="current-password"
        />
      </div>
      <button class="btn" type="submit" :disabled="loading">
        {{ loading ? '登录中...' : '登录' }}
      </button>
      <div class="auth-switch">
        还没有账户？
        <RouterLink class="link" to="/register">去注册</RouterLink>
      </div>
    </form>

    <div class="card demo-card">
      <div class="row-between">
        <strong>演示账号</strong>
        <span class="muted">点一下自动填充，再获取验证码</span>
      </div>
      <button
        class="demo-item"
        type="button"
        @click="fill('13900000001@example.com', '123456')"
      >
        <span>演示用户 A</span>
        <span class="muted demo-mail">13900000001@example.com / 123456</span>
      </button>
      <button
        class="demo-item"
        type="button"
        @click="fill('13900000002@example.com', '123456')"
      >
        <span>演示用户 B</span>
        <span class="muted demo-mail">13900000002@example.com / 123456</span>
      </button>
      <button
        class="demo-item"
        type="button"
        @click="fill('13800000000@example.com', 'admin123')"
      >
        <span>管理员</span>
        <span class="muted demo-mail">13800000000@example.com / admin123</span>
      </button>
    </div>

  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { sendEmailCode } from '../api'
import { useEmailCode } from '../composables/useEmailCode'
import { useUserStore } from '../stores/user'
import { isValidEmail, normalizeEmail } from '../utils/email'
import { showToast } from '../utils/toast'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const form = reactive({ email: '', email_code: '', password: '' })
const devCode = ref('')
const loading = ref(false)

const {
  sending: codeSending,
  seconds: codeSeconds,
  send: sendCode
} = useEmailCode({
  getEmail: () => form.email,
  sendRequest: (email) => sendEmailCode({ email, purpose: 'login' }),
  onCode: (code) => {
    form.email_code = code
    devCode.value = code
  }
})

function fill(email, password) {
  form.email = email
  form.password = password
  form.email_code = ''
  devCode.value = ''
}

async function submit() {
  const email = normalizeEmail(form.email)
  if (!isValidEmail(email)) {
    showToast('请输入正确的邮箱', 'error')
    return
  }
  if (!form.password) {
    showToast('请输入密码', 'error')
    return
  }
  if (!/^\d{6}$/.test(form.email_code.trim())) {
    showToast('请输入 6 位邮箱验证码', 'error')
    return
  }
  loading.value = true
  try {
    const loggedInUser = await userStore.login({
      email,
      password: form.password,
      email_code: form.email_code.trim()
    })
    showToast('登录成功', 'success')
    const target = route.query.redirect || (loggedInUser?.is_admin ? '/admin' : '/')
    router.replace(String(target))
  } catch {
    // 错误提示已经由 axios 拦截器统一弹出
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  padding: 38px 16px 32px;
  background:
    radial-gradient(circle at 20% 0%, var(--primary-soft), transparent 42%),
    var(--bg);
}

.auth-hero {
  margin-bottom: 24px;
  text-align: center;
}

.auth-logo {
  display: grid;
  place-items: center;
  width: 72px;
  height: 72px;
  margin: 0 auto 12px;
  border-radius: 24px;
  background: linear-gradient(145deg, var(--primary), var(--primary-2));
  box-shadow: 0 14px 30px color-mix(in srgb, var(--primary) 28%, transparent);
  font-size: 38px;
}

.auth-hero h1 {
  margin: 0;
  font-size: 28px;
  letter-spacing: -0.03em;
}

.auth-hero p {
  margin: 8px 0 0;
  color: var(--muted);
  font-size: 13px;
}

.auth-form {
  margin-bottom: 14px;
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

.demo-card {
  padding: 14px 16px 6px;
}

.demo-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
  padding: 12px 0;
  border: 0;
  border-bottom: 1px solid var(--border);
  background: transparent;
  color: var(--text);
  font-size: 13px;
  text-align: left;
  cursor: pointer;
}

.demo-item:last-child {
  border-bottom: 0;
}

.demo-mail {
  font-size: 11px;
  text-align: right;
  word-break: break-all;
}

</style>

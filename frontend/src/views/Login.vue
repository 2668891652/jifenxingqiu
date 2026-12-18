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

  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import { isValidEmail, normalizeEmail } from '../utils/email'
import { showToast } from '../utils/toast'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const form = reactive({ email: '', password: '' })
const loading = ref(false)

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
  loading.value = true
  try {
    const loggedInUser = await userStore.login({
      email,
      password: form.password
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

.auth-switch {
  margin-top: 16px;
  color: var(--muted);
  font-size: 13px;
  text-align: center;
}

</style>

<template>
  <div>
    <div class="section-head">
      <h2>邮箱配置</h2>
      <span class="muted">注册、登录、修改登录密码的验证码发信设置</span>
    </div>

    <div class="card status-card">
      <div class="status-row">
        <span
          class="status-pill"
          :class="{ on: !form.dev_mode && savedConfigured }"
        >
          {{ statusLabel }}
        </span>
        <span class="muted">配置来源：{{ sourceLabel }}</span>
      </div>
      <p class="muted tip">
        保存后立即生效，无需重启后端。验证码用于注册、登录、修改登录密码。
      </p>
    </div>

    <form class="card form-card" @submit.prevent="save">
      <label class="switch-row">
        <input v-model="form.dev_mode" type="checkbox" />
        <span>
          <strong>开发模式</strong>
          <span class="muted">
            开启后不真实发邮件，验证码直接返回前端并自动填入；关闭后通过下面的 Gmail 配置真实发信。
          </span>
        </span>
      </label>

      <div class="form-grid">
        <div class="field">
          <label for="email-smtp-user">发信 Gmail 邮箱</label>
          <input
            id="email-smtp-user"
            v-model.trim="form.smtp_user"
            class="input"
            type="email"
            maxlength="254"
            placeholder="your-google-email@gmail.com"
            autocomplete="off"
          />
          <span class="field-help">
            建议使用自己的 Gmail；需要在 Google 账号开启两步验证并生成应用专用密码。
          </span>
        </div>
        <div class="field">
          <label for="email-smtp-password">Google 应用专用密码</label>
          <input
            id="email-smtp-password"
            v-model="form.smtp_password"
            class="input"
            type="password"
            maxlength="200"
            :placeholder="hasPassword ? '已保存，留空表示不修改' : '请输入 16 位应用专用密码'"
            autocomplete="new-password"
          />
          <span class="field-help">
            {{
              hasPassword
                ? '密码已加密保存，不会回传或显示。更换 Gmail 邮箱时请同时填写新的应用专用密码。'
                : '不要填 Google 登录密码；需在 Google 账号安全设置中生成应用专用密码。'
            }}
          </span>
        </div>
        <div class="field">
          <label for="email-smtp-from">发件人邮箱（可选）</label>
          <input
            id="email-smtp-from"
            v-model.trim="form.smtp_from"
            class="input"
            type="email"
            maxlength="254"
            placeholder="留空默认与发信 Gmail 邮箱相同"
            autocomplete="off"
          />
        </div>
        <div class="field">
          <label for="email-test-recipient">测试收件邮箱（可选）</label>
          <input
            id="email-test-recipient"
            v-model.trim="form.email_test_recipient"
            class="input"
            type="email"
            maxlength="254"
            placeholder="留空则演示账号自动发到发信 Gmail"
            autocomplete="off"
          />
          <span class="field-help">
            填写后所有验证码都实际发到这个邮箱；留空时 @example.com 演示账号的验证码自动发到发信 Gmail，真实用户发到自己的邮箱。
          </span>
        </div>
        <div class="field">
          <label for="email-smtp-host">SMTP 服务器</label>
          <input
            id="email-smtp-host"
            v-model.trim="form.smtp_host"
            class="input"
            maxlength="100"
            placeholder="smtp.gmail.com"
            autocomplete="off"
          />
        </div>
        <div class="field">
          <label for="email-smtp-port">SMTP 端口</label>
          <input
            id="email-smtp-port"
            v-model.number="form.smtp_port"
            class="input"
            type="number"
            min="1"
            max="65535"
            step="1"
          />
          <span class="field-help">Gmail 推荐 587（STARTTLS）或 465（SSL）。</span>
        </div>
        <div class="field">
          <label for="email-ttl">验证码有效期（分钟）</label>
          <input
            id="email-ttl"
            v-model.number="form.ttl_minutes"
            class="input"
            type="number"
            min="1"
            max="60"
            step="1"
          />
        </div>
        <div class="field">
          <label for="email-resend">重发间隔（秒）</label>
          <input
            id="email-resend"
            v-model.number="form.resend_seconds"
            class="input"
            type="number"
            min="10"
            max="600"
            step="1"
          />
        </div>
      </div>

      <p v-if="form.dev_mode" class="dev-note">
        当前为开发模式：验证码不会真实发送，会在登录/注册/改密页面自动填入；后端日志也会输出验证码。
      </p>
      <p v-if="!form.dev_mode && !savedConfigured" class="dev-note warn">
        关闭开发模式前，请先填写发信 Gmail 邮箱和应用专用密码并保存。
      </p>
      <p v-if="dirty" class="dev-note warn">
        有未保存的修改，请点击“保存配置”后生效；测试邮件使用最近一次保存的配置。
      </p>

      <div class="actions">
        <button class="btn" type="submit" :disabled="saving">
          {{ saveLabel }}
        </button>
        <button
          class="btn btn-ghost"
          type="button"
          :disabled="testDisabled"
          @click="sendTest"
        >
          {{ testing ? '发送中...' : '发送测试邮件' }}
        </button>
      </div>
      <p class="muted test-help">
        测试邮件使用已保存的配置：有测试收件邮箱则发到测试邮箱，否则发到发信 Gmail；修改后需先保存，开发模式下不能发送测试邮件。
      </p>
      <p v-if="updatedAt" class="muted updated">
        最近更新：{{ formatDate(updatedAt, true) }}
      </p>
    </form>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import {
  getAdminEmailSettings,
  testAdminEmailSettings,
  updateAdminEmailSettings
} from '../../api'
import { formatDate } from '../../utils/format'
import { showToast } from '../../utils/toast'

const form = reactive({
  smtp_host: 'smtp.gmail.com',
  smtp_port: 587,
  smtp_user: '',
  smtp_password: '',
  smtp_from: '',
  email_test_recipient: '',
  dev_mode: true,
  ttl_minutes: 10,
  resend_seconds: 60
})
const hasPassword = ref(false)
const savedConfigured = ref(false)
const source = ref('env')
const updatedAt = ref('')
const saving = ref(false)
const testing = ref(false)
const hydrating = ref(false)
const dirty = ref(false)

const statusLabel = computed(() => {
  if (form.dev_mode) return dirty.value ? '开发模式（未保存）' : '开发模式'
  if (!savedConfigured.value) return '未配置'
  return dirty.value ? 'Gmail 已配置（未保存）' : 'Gmail 已配置'
})
const sourceLabel = computed(() =>
  source.value === 'database' ? '管理员后台' : '环境变量 / 默认'
)
const testDisabled = computed(
  () =>
    saving.value ||
    testing.value ||
    dirty.value ||
    form.dev_mode ||
    !savedConfigured.value
)
const saveLabel = computed(() => {
  if (saving.value) return '保存中...'
  if (!form.dev_mode && dirty.value) return '保存并关闭开发模式'
  return '保存配置'
})

async function applySettings(data) {
  hydrating.value = true
  form.smtp_host = data.smtp_host || 'smtp.gmail.com'
  form.smtp_port = Number(data.smtp_port) || 587
  form.smtp_user = data.smtp_user || ''
  form.smtp_password = ''
  form.smtp_from = data.smtp_from || ''
  form.email_test_recipient = data.email_test_recipient || ''
  form.dev_mode = Boolean(data.dev_mode)
  form.ttl_minutes = Math.max(
    1,
    Math.round(Number(data.code_ttl_seconds || 600) / 60)
  )
  form.resend_seconds = Number(data.code_resend_seconds) || 60
  hasPassword.value = Boolean(data.has_password)
  savedConfigured.value = Boolean(data.configured)
  source.value = data.source || 'env'
  updatedAt.value = data.updated_at || ''
  await nextTick()
  dirty.value = false
  hydrating.value = false
}

watch(
  form,
  () => {
    if (!hydrating.value) dirty.value = true
  },
  { deep: true }
)

async function load() {
  try {
    await applySettings(await getAdminEmailSettings())
  } catch {
    // 拦截器已提示
  }
}

function buildPayload() {
  const payload = {
    smtp_host: form.smtp_host.trim() || 'smtp.gmail.com',
    smtp_port: Number(form.smtp_port),
    smtp_user: form.smtp_user.trim(),
    smtp_from: form.smtp_from.trim(),
    email_test_recipient: form.email_test_recipient.trim(),
    dev_mode: form.dev_mode,
    code_ttl_seconds: Math.round(Number(form.ttl_minutes) * 60),
    code_resend_seconds: Number(form.resend_seconds)
  }
  if (form.smtp_password) payload.smtp_password = form.smtp_password
  return payload
}

async function save() {
  if (saving.value) return
  if (!form.dev_mode && !form.smtp_user.trim()) {
    showToast('请填写发信 Gmail 邮箱', 'error')
    return
  }
  if (!form.dev_mode && !form.smtp_password && !hasPassword.value) {
    showToast('请填写 Google 应用专用密码，或开启开发模式', 'error')
    return
  }
  const port = Number(form.smtp_port)
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    showToast('SMTP 端口需为 1-65535 的整数', 'error')
    return
  }
  const ttl = Math.round(Number(form.ttl_minutes) * 60)
  if (!Number.isFinite(ttl) || ttl < 60 || ttl > 3600) {
    showToast('验证码有效期需在 1-60 分钟之间', 'error')
    return
  }
  const resend = Number(form.resend_seconds)
  if (!Number.isFinite(resend) || resend < 10 || resend > 600) {
    showToast('重发间隔需在 10-600 秒之间', 'error')
    return
  }
  saving.value = true
  try {
    const data = await updateAdminEmailSettings(buildPayload())
    await applySettings(data)
    showToast(
      data.dev_mode
        ? '配置已保存，开发模式已开启'
        : '配置已保存，开发模式已关闭',
      'success'
    )
  } catch {
    // 拦截器已提示
  } finally {
    saving.value = false
  }
}

async function sendTest() {
  if (testDisabled.value) return
  testing.value = true
  try {
    const data = await testAdminEmailSettings({})
    showToast(`测试邮件已发送至 ${data.sent_to}`, 'success')
  } catch {
    // 拦截器已提示
  } finally {
    testing.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.status-card {
  margin-bottom: 12px;
  padding: 14px;
}

.status-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.status-pill {
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 12px;
  font-weight: 700;
}

.status-pill.on {
  background: #e7f7ee;
  color: #18864b;
}

.tip {
  margin: 8px 0 0;
  line-height: 1.6;
}

.form-card {
  padding: 14px;
}

.switch-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin-bottom: 14px;
  padding: 12px;
  border-radius: 12px;
  background: var(--bg);
  cursor: pointer;
}

.switch-row input {
  width: 18px;
  height: 18px;
  margin-top: 2px;
  accent-color: var(--primary);
}

.switch-row > span {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 13px;
}

.switch-row .muted {
  font-size: 12px;
  line-height: 1.6;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 4px 14px;
}

.dev-note {
  margin: 4px 0 12px;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 12px;
  line-height: 1.6;
}

.dev-note.warn {
  background: #fff4e5;
  color: #a15c00;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 6px;
}

.actions .btn {
  width: auto;
  min-height: 40px;
  padding: 8px 16px;
  font-size: 13px;
}

.test-help {
  margin: 10px 0 0;
  font-size: 11px;
  line-height: 1.6;
}

.updated {
  margin: 6px 0 0;
  font-size: 11px;
}
</style>

<template>
  <div class="page no-tab settings-page">
    <NavBar title="个人资料与安全" />

    <section class="card settings-card">
      <h3>个人资料</h3>
      <div class="avatar-row">
        <div class="avatar-preview">
          <img v-if="avatarPreview" :src="avatarPreview" alt="头像预览" />
          <span v-else>{{ initial }}</span>
        </div>
        <div class="grow">
          <p class="muted avatar-tip">
            支持 JPG / PNG / WebP，上传后会自动压缩；选好后点击下方“保存资料”。
          </p>
          <div class="avatar-actions">
            <button class="btn btn-ghost btn-small" type="button" @click="pickAvatar">
              更换头像
            </button>
            <button
              v-if="avatarPreview"
              class="btn btn-plain btn-small"
              type="button"
              @click="resetAvatar"
            >
              恢复默认
            </button>
          </div>
          <input
            ref="fileInput"
            class="file-input"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            @change="onAvatarChange"
          />
        </div>
      </div>

      <div class="field">
        <label for="settings-nickname">昵称</label>
        <input
          id="settings-nickname"
          v-model.trim="profileForm.nickname"
          class="input"
          maxlength="20"
          placeholder="请输入昵称"
        />
        <span class="field-help">昵称会显示在首页、个人中心和团队列表中。</span>
      </div>

      <button class="btn" type="button" :disabled="profileSaving" @click="saveProfile">
        {{ profileSaving ? '保存中...' : '保存资料' }}
      </button>

      <p class="muted meta-line">
        用户ID {{ user?.uid || '—' }} · {{ maskEmail(user?.email) }} ·
        <span class="level-pill" :class="levelClass(user?.level)">
          {{ levelLabel(user?.level) }}
        </span>
      </p>
    </section>

    <section class="card settings-card">
      <div class="security-head">
        <h3>身份认证（模拟）</h3>
        <span class="status-pill" :class="{ on: identityVerified }">
          {{ identityVerified ? '已认证' : '未认证' }}
        </span>
      </div>
      <p class="muted section-tip">
        纯模拟认证：不接入公安或第三方核验，不采集照片；只保存模拟姓名和脱敏证件号，请勿填写真实身份证信息。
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
          <label for="identity-name">姓名（模拟）</label>
          <input
            id="identity-name"
            v-model.trim="identityForm.real_name"
            class="input"
            maxlength="30"
            placeholder="例如：张三"
          />
        </div>
        <div class="field">
          <label for="identity-number">身份证号（模拟）</label>
          <input
            id="identity-number"
            v-model.trim="identityForm.id_number"
            class="input"
            maxlength="18"
            autocomplete="off"
            placeholder="18 位模拟号码，例如 110101199001011234"
          />
          <span class="field-help">请勿填写真实身份证号；提交后立即显示“已认证”。</span>
        </div>
        <button class="btn" type="submit" :disabled="identitySaving">
          {{ identitySaving ? '认证中...' : '提交模拟认证' }}
        </button>
      </form>
    </section>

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
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import {
  changePassword,
  sendChangePasswordCode,
  setPaymentPassword,
  updateMe,
  verifyIdentity
} from '../api'
import NavBar from '../components/NavBar.vue'
import { useEmailCode } from '../composables/useEmailCode'
import { useUserStore } from '../stores/user'
import { formatDate, maskEmail } from '../utils/format'
import { levelClass, levelLabel } from '../utils/levels'
import { showToast } from '../utils/toast'

const userStore = useUserStore()
const user = computed(() => userStore.user)
const initial = computed(() => (user.value?.nickname || '积分').slice(0, 1))
const hasPayPassword = computed(() => Boolean(user.value?.has_pay_password))
const identityVerified = computed(() => Boolean(user.value?.identity_verified))

const fileInput = ref(null)
const avatarPreview = ref(userStore.user?.avatar || '')
const avatarChanged = ref(false)
const profileForm = reactive({ nickname: userStore.user?.nickname || '' })
const profileSaving = ref(false)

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
const payPwd = reactive({ old_password: '', new_password: '', confirm: '' })
const paySaving = ref(false)
const identityForm = reactive({ real_name: '', id_number: '' })
const identitySaving = ref(false)

async function submitIdentity() {
  if (identitySaving.value) return
  const name = identityForm.real_name.trim()
  const number = identityForm.id_number.trim().toUpperCase()
  if (name.length < 2) {
    showToast('请输入至少 2 个字符的姓名', 'error')
    return
  }
  if (!/^[1-9]\d{16}[\dX]$/.test(number)) {
    showToast('请输入 18 位模拟身份证号（最后一位可为 X）', 'error')
    return
  }
  identitySaving.value = true
  try {
    const updated = await verifyIdentity({ real_name: name, id_number: number })
    userStore.user = updated
    showToast('模拟身份认证完成', 'success')
  } catch {
    // 拦截器已提示
  } finally {
    identitySaving.value = false
  }
}

function pickAvatar() {
  fileInput.value?.click()
}

function resetAvatar() {
  avatarPreview.value = ''
  avatarChanged.value = true
}

function onAvatarChange(event) {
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
      canvas.width = 200
      canvas.height = 200
      const ctx = canvas.getContext('2d')
      if (!ctx) {
        showToast('头像处理失败', 'error')
        return
      }
      ctx.fillStyle = '#ffffff'
      ctx.fillRect(0, 0, 200, 200)
      const side = Math.min(img.width, img.height)
      const sx = (img.width - side) / 2
      const sy = (img.height - side) / 2
      ctx.drawImage(img, sx, sy, side, side, 0, 0, 200, 200)
      avatarPreview.value = canvas.toDataURL('image/jpeg', 0.82)
      avatarChanged.value = true
    }
    img.onerror = () => showToast('图片读取失败', 'error')
    img.src = reader.result
  }
  reader.onerror = () => showToast('图片读取失败', 'error')
  reader.readAsDataURL(file)
}

async function saveProfile() {
  if (profileSaving.value) return
  const nickname = profileForm.nickname.trim()
  if (!nickname) {
    showToast('请输入昵称', 'error')
    return
  }
  const payload = {}
  if (nickname !== (user.value?.nickname || '')) payload.nickname = nickname
  if (avatarChanged.value) payload.avatar = avatarPreview.value
  if (!Object.keys(payload).length) {
    showToast('资料没有变化', 'success')
    return
  }
  profileSaving.value = true
  try {
    const updated = await updateMe(payload)
    userStore.user = updated
    profileForm.nickname = updated.nickname
    avatarPreview.value = updated.avatar || ''
    avatarChanged.value = false
    showToast('资料已保存', 'success')
  } catch {
    // 拦截器已提示
  } finally {
    profileSaving.value = false
  }
}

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
.settings-page {
  padding-bottom: 48px;
}

.settings-card {
  margin-bottom: 12px;
  padding: 18px;
}

.settings-card h3 {
  margin: 0 0 10px;
  font-size: 16px;
}

.avatar-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 14px;
}

.avatar-preview {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 72px;
  height: 72px;
  overflow: hidden;
  border-radius: 50%;
  background: linear-gradient(145deg, var(--primary), var(--primary-2));
  color: #fff;
  font-size: 28px;
  font-weight: 700;
}

.avatar-preview img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.avatar-tip {
  margin: 0 0 8px;
  font-size: 12px;
  line-height: 1.6;
}

.avatar-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.avatar-actions .btn {
  flex: 0 0 auto;
  width: auto;
}

.file-input {
  display: none;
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

.meta-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin: 12px 0 0;
  font-size: 11px;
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

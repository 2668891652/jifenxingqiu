<template>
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
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { updateMe } from '../../api'
import { useUserStore } from '../../stores/user'
import { maskEmail } from '../../utils/format'
import { levelClass, levelLabel } from '../../utils/levels'
import { showToast } from '../../utils/toast'

const userStore = useUserStore()
const user = computed(() => userStore.user)
const initial = computed(() => (user.value?.nickname || '积分').slice(0, 1))

const fileInput = ref(null)
const avatarPreview = ref(userStore.user?.avatar || '')
const avatarChanged = ref(false)
const profileForm = reactive({ nickname: userStore.user?.nickname || '' })
const profileSaving = ref(false)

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

.meta-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin: 12px 0 0;
  font-size: 11px;
  line-height: 1.6;
}
</style>

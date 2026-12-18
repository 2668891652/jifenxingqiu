<template>
  <div class="page no-tab">
    <NavBar title="邀请好友" />

    <div v-if="loading && !info" class="loading">加载中...</div>

    <template v-else-if="info">
      <section class="invite-hero">
        <div class="invite-hero-icon">🎉</div>
        <h2>邀请好友一起攒积分</h2>
        <p>
          好友扫描海报二维码或填写你的邀请码注册成功，
          会自动加入你的团队。
        </p>

        <div class="invite-code-box">
          <span>我的邀请码</span>
          <strong>{{ info.code }}</strong>
        </div>

        <div class="invite-actions">
          <button class="btn invite-btn" type="button" @click="copyCode">复制邀请码</button>
        </div>
      </section>

      <div class="invite-stats">
        <div class="card stat-card">
          <span>直推人数</span>
          <strong>{{ info.direct_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>团队总人数</span>
          <strong>{{ info.team_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>团队奖励</span>
          <strong>{{ formatPoints(info.team_reward_total) }}</strong>
        </div>
      </div>

      <div class="section-head">
        <h2>邀请海报</h2>
        <span class="muted">保存后发给好友</span>
      </div>

      <div class="card poster-card">
        <img v-if="posterUrl" :src="posterUrl" alt="积分星球邀请海报" class="poster-image" />
        <div v-else class="loading">海报生成中...</div>
        <button class="btn poster-save" type="button" :disabled="!posterUrl" @click="savePoster">
          保存海报
        </button>
        <p class="muted poster-hint">
          手机端可长按图片保存。二维码会打开注册页并自动填入你的邀请码。
        </p>
      </div>

      <div class="card rules-card">
        <h3>邀请规则</h3>
        <p class="muted">· 好友扫描海报二维码或填写你的邀请码注册成功后，会成为你的直推好友。</p>
        <p class="muted">· 直推好友认购体验计划后，每期产出时你额外获得当期收益的 50%。</p>
        <p class="muted">· 直推好友认购其他计划后，每期产出时你额外获得 10%，你的上级额外获得 5%；团队奖励最多两级。</p>
        <p class="muted">· SVIP 特权：邀请链上任意下级认购其他计划（非体验计划）时，SVIP 立即获得认购消耗积分的 5%；体验计划不发放 SVIP 特权奖励；若链上有多个 SVIP，各自获得 5%。</p>
        <p class="muted">· 团队产出奖励随每期产出自动入账；SVIP 特权奖励在认购时立即入账；注册本身不发放邀请积分奖励。</p>
        <p class="muted">· 团队总人数包含直推和所有层级的间接好友（不含自己），只做展示；更高层级不参与团队奖励。</p>
      </div>

      <div class="section-head">
        <h2>我的团队</h2>
        <span class="muted">{{ filteredTeam.length }} 人</span>
      </div>

      <div class="chip-row">
        <button
          v-for="tab in teamTabs"
          :key="tab.value"
          class="chip"
          :class="{ active: teamFilter === tab.value }"
          type="button"
          @click="teamFilter = tab.value"
        >
          {{ tab.label }}
        </button>
      </div>

      <div class="card records-card">
        <div v-for="member in filteredTeam" :key="member.id" class="record-row">
          <div class="record-avatar">
            <img v-if="member.avatar" :src="member.avatar" alt="" />
            <template v-else>{{ member.nickname.slice(0, 1) }}</template>
          </div>
          <div class="grow">
            <div class="record-name-line">
              <span class="record-name">{{ member.nickname }}</span>
              <span class="level-pill" :class="levelClass(member.level)">
                {{ levelLabel(member.level) }}
              </span>
              <span class="tag team-tag" :class="{ indirect: member.team_level > 1 }">
                {{ member.team_level === 1 ? '直推' : `间接 · 第${member.team_level}层` }}
              </span>
            </div>
            <div class="muted record-phone">ID {{ member.uid }} · {{ member.email }}</div>
            <div class="muted record-date">
              加入 {{ formatDate(member.created_at) }}
              <template v-if="member.team_level > 1 && member.parent_nickname">
                · 上级 {{ member.parent_nickname }}
              </template>
            </div>
          </div>
        </div>
        <EmptyState
          v-if="!filteredTeam.length"
          icon="🤝"
          text="还没有团队成员，快去分享吧"
        />
      </div>
    </template>

    <EmptyState v-else icon="🎁" text="邀请信息加载失败" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import qrcode from 'qrcode-generator'
import { getInviteInfo } from '../api'
import EmptyState from '../components/EmptyState.vue'
import NavBar from '../components/NavBar.vue'
import { useUserStore } from '../stores/user'
import { copyText } from '../utils/clipboard'
import { formatDate, formatPoints } from '../utils/format'
import { levelClass, levelLabel } from '../utils/levels'
import { showToast } from '../utils/toast'

const FONT_FAMILY = '"PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif'
const userStore = useUserStore()
const info = ref(null)
const loading = ref(true)
const posterUrl = ref('')
const teamFilter = ref('all')
const teamTabs = [
  { value: 'all', label: '全部成员' },
  { value: 'direct', label: '直推好友' },
  { value: 'indirect', label: '间接成员' }
]
const filteredTeam = computed(() => {
  const rows = info.value?.team_records || []
  if (teamFilter.value === 'direct') return rows.filter((item) => item.team_level === 1)
  if (teamFilter.value === 'indirect') return rows.filter((item) => item.team_level > 1)
  return rows
})

function roundRect(ctx, x, y, width, height, radius) {
  ctx.beginPath()
  ctx.moveTo(x + radius, y)
  ctx.arcTo(x + width, y, x + width, y + height, radius)
  ctx.arcTo(x + width, y + height, x, y + height, radius)
  ctx.arcTo(x, y + height, x, y, radius)
  ctx.arcTo(x, y, x + width, y, radius)
  ctx.closePath()
}

function drawSpacedText(ctx, text, centerX, y, spacing) {
  const chars = Array.from(text)
  const widths = chars.map((char) => ctx.measureText(char).width)
  const total =
    widths.reduce((sum, width) => sum + width, 0) +
    spacing * Math.max(0, chars.length - 1)
  let currentX = centerX - total / 2
  ctx.save()
  ctx.textAlign = 'left'
  chars.forEach((char, index) => {
    ctx.fillText(char, currentX, y)
    currentX += widths[index] + spacing
  })
  ctx.restore()
}

function drawPoster() {
  if (!info.value) return
  const canvas = document.createElement('canvas')
  canvas.width = 750
  canvas.height = 1100
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const styles = getComputedStyle(document.documentElement)
  const primary = styles.getPropertyValue('--primary').trim() || '#e4393c'
  const primary2 = styles.getPropertyValue('--primary-2').trim() || '#ff7a45'
  const dark = '#1f2430'
  const muted = '#8b93a7'

  const background = ctx.createLinearGradient(0, 0, canvas.width, canvas.height)
  background.addColorStop(0, primary)
  background.addColorStop(1, primary2)
  ctx.fillStyle = background
  ctx.fillRect(0, 0, canvas.width, canvas.height)

  ctx.save()
  ctx.globalAlpha = 0.1
  ctx.fillStyle = '#ffffff'
  ctx.beginPath()
  ctx.arc(660, 80, 220, 0, Math.PI * 2)
  ctx.fill()
  ctx.beginPath()
  ctx.arc(70, 1020, 190, 0, Math.PI * 2)
  ctx.fill()
  ctx.restore()

  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillStyle = 'rgba(255, 255, 255, 0.85)'
  ctx.font = `600 24px ${FONT_FAMILY}`
  ctx.fillText('INVITATION', 375, 95)
  ctx.fillStyle = '#ffffff'
  ctx.font = `bold 78px ${FONT_FAMILY}`
  ctx.fillText('积分星球', 375, 180)
  ctx.fillStyle = 'rgba(255, 255, 255, 0.92)'
  ctx.font = `500 27px ${FONT_FAMILY}`
  ctx.fillText('邀请你一起攒积分', 375, 250)

  ctx.fillStyle = '#ffffff'
  roundRect(ctx, 50, 300, 650, 680, 36)
  ctx.fill()

  const nickname = Array.from(userStore.user?.nickname || '积分星球用户')
    .slice(0, 12)
    .join('')
  ctx.fillStyle = muted
  ctx.font = `500 23px ${FONT_FAMILY}`
  ctx.fillText(`来自 ${nickname} 的邀请`, 375, 360)
  ctx.fillStyle = muted
  ctx.font = `500 20px ${FONT_FAMILY}`
  ctx.fillText('我的邀请码', 375, 410)
  ctx.fillStyle = primary
  ctx.font = `bold 64px ${FONT_FAMILY}`
  drawSpacedText(ctx, info.value.code, 375, 480, 10)

  const qr = qrcode(0, 'M')
  qr.addData(`${window.location.origin}/register?code=${info.value.code}`)
  qr.make()
  const count = qr.getModuleCount()
  const quiet = 2
  const total = count + quiet * 2
  const cell = Math.max(2, Math.floor(300 / total))
  const size = cell * total
  const qrX = Math.round(375 - size / 2)
  const qrY = 530
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(qrX, qrY, size, size)
  ctx.strokeStyle = '#e9edf5'
  ctx.lineWidth = 2
  ctx.strokeRect(qrX, qrY, size, size)
  ctx.fillStyle = dark
  for (let row = 0; row < count; row += 1) {
    for (let col = 0; col < count; col += 1) {
      if (qr.isDark(row, col)) {
        ctx.fillRect(
          qrX + (col + quiet) * cell,
          qrY + (row + quiet) * cell,
          cell,
          cell
        )
      }
    }
  }

  ctx.fillStyle = dark
  ctx.font = `600 24px ${FONT_FAMILY}`
  ctx.fillText('扫码注册，自动填入邀请码', 375, 890)
  ctx.fillStyle = muted
  ctx.font = `500 20px ${FONT_FAMILY}`
  ctx.fillText('好友注册成功，自动加入你的团队', 375, 928)

  ctx.fillStyle = '#ffffff'
  ctx.font = `500 24px ${FONT_FAMILY}`
  ctx.fillText('积分星球', 375, 1025)

  posterUrl.value = canvas.toDataURL('image/png')
}

async function load() {
  loading.value = true
  posterUrl.value = ''
  try {
    info.value = await getInviteInfo()
    try {
      drawPoster()
    } catch {
      showToast('海报生成失败，请刷新重试', 'error')
    }
  } catch {
    info.value = null
  } finally {
    loading.value = false
  }
}

async function copyCode() {
  const ok = await copyText(info.value.code)
  showToast(ok ? '邀请码已复制' : '复制失败，请手动选择复制', ok ? 'success' : 'error')
}

function savePoster() {
  if (!posterUrl.value || !info.value) return
  const link = document.createElement('a')
  link.href = posterUrl.value
  link.download = `积分星球邀请海报-${info.value.code}.png`
  document.body.appendChild(link)
  link.click()
  link.remove()
  showToast('海报已保存', 'success')
}

onMounted(load)
</script>

<style scoped>
.invite-hero {
  padding: 22px 20px;
  border-radius: 22px;
  background: linear-gradient(135deg, var(--primary), var(--primary-2));
  box-shadow: 0 16px 34px color-mix(in srgb, var(--primary) 28%, transparent);
  color: #fff;
  text-align: center;
}

.invite-hero-icon {
  display: grid;
  place-items: center;
  width: 66px;
  height: 66px;
  margin: 0 auto 10px;
  border-radius: 22px;
  background: rgba(255, 255, 255, 0.18);
  font-size: 32px;
}

.invite-hero h2 {
  margin: 0 0 8px;
  font-size: 21px;
}

.invite-hero p {
  margin: 0 auto;
  max-width: 320px;
  font-size: 13px;
  line-height: 1.7;
  opacity: 0.9;
}

.invite-code-box {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin: 18px auto 14px;
  padding: 12px;
  border: 1px dashed rgba(255, 255, 255, 0.45);
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.12);
}

.invite-code-box span {
  font-size: 11px;
  opacity: 0.8;
}

.invite-code-box strong {
  font-size: 28px;
  letter-spacing: 0.16em;
}

.invite-actions {
  display: block;
}

.invite-btn {
  background: #fff;
  color: var(--primary);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.08);
}

.invite-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-top: 12px;
}

.stat-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px;
}

.stat-card span {
  color: var(--muted);
  font-size: 12px;
}

.stat-card strong {
  font-size: 20px;
  word-break: break-all;
}

.poster-card {
  padding: 12px;
}

.poster-image {
  display: block;
  width: 100%;
  height: auto;
  border-radius: 16px;
  box-shadow: 0 10px 28px rgba(30, 40, 70, 0.08);
}

.poster-save {
  margin-top: 12px;
}

.poster-hint {
  margin: 10px 0 0;
  font-size: 11px;
  line-height: 1.6;
  text-align: center;
}

.rules-card {
  margin-top: 12px;
}

.rules-card h3 {
  margin: 0 0 8px;
  font-size: 16px;
}

.rules-card p {
  margin: 6px 0 0;
  line-height: 1.6;
}

.records-card {
  padding-top: 4px;
  padding-bottom: 4px;
}

.record-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
}

.record-row:last-child {
  border-bottom: 0;
}

.record-name-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.team-tag {
  padding: 1px 6px;
  font-size: 10px;
}

.team-tag.indirect {
  background: #f1f3f7;
  color: var(--muted);
}

.record-avatar {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 38px;
  height: 38px;
  overflow: hidden;
  border-radius: 50%;
  background: var(--primary-soft);
  color: var(--primary);
  font-size: 15px;
  font-weight: 700;
}

.record-avatar img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.record-name {
  font-size: 14px;
  font-weight: 600;
}

.record-phone,
.record-date {
  margin-top: 2px;
  font-size: 11px;
}
</style>

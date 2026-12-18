<template>
  <div>
    <div v-if="loading && !stats" class="loading">加载中...</div>

    <template v-else-if="stats">
      <div class="stats-grid">
        <div class="card stat-card">
          <span>用户总数</span>
          <strong>{{ stats.user_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>邀请关系</span>
          <strong>{{ stats.invite_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>团队长</span>
          <strong>{{ stats.inviter_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>已认证用户</span>
          <strong>{{ stats.verified_user_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>积分计划</span>
          <strong>{{ stats.active_task_count }}/{{ stats.task_count }}</strong>
          <small>上架 / 总数</small>
        </div>
        <div class="card stat-card">
          <span>商城商品</span>
          <strong>{{ stats.product_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>认购订单</span>
          <strong>{{ stats.order_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>兑换订单</span>
          <strong>{{ stats.exchange_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>待审核充值</span>
          <strong>{{ stats.pending_recharge_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>待审核提现</span>
          <strong>{{ stats.pending_withdraw_count }}</strong>
        </div>
        <div class="card stat-card">
          <span>累计发放积分</span>
          <strong>{{ formatPoints(stats.points_issued) }}</strong>
        </div>
        <div class="card stat-card span-2">
          <span>当前用户积分总额</span>
          <strong>{{ formatPoints(stats.total_points) }}</strong>
        </div>
      </div>

      <div v-if="stats.top_inviters && stats.top_inviters.length" class="card leaders-card">
        <div class="leaders-head">
          <h3>团队长排行</h3>
          <RouterLink class="link" to="/admin/users">用户管理 ›</RouterLink>
        </div>
        <p class="muted leaders-tip">按团队总人数排序，显示直推 / 团队</p>
        <div v-for="(leader, index) in stats.top_inviters" :key="leader.id" class="leader-row">
          <span class="leader-rank" :class="{ top: index < 3 }">{{ index + 1 }}</span>
          <div class="grow">
            <strong>{{ leader.nickname }}</strong>
            <div class="muted leader-meta">
              用户ID {{ leader.uid }} · {{ levelLabel(leader.level) }}
            </div>
          </div>
          <div class="leader-counts">
            <span>直推 {{ leader.direct_count }}</span>
            <span>团队 {{ leader.team_count }}</span>
          </div>
        </div>
      </div>

      <div class="card review-card">
        <div>
          <h3>充值提现审核</h3>
          <p class="muted">
            待审核充值 {{ stats.pending_recharge_count }} 笔，待审核提现
            {{ stats.pending_withdraw_count }} 笔。
          </p>
        </div>
        <RouterLink class="btn btn-ghost" to="/admin/wallet">去审核</RouterLink>
      </div>

      <div class="card quick-settings-card">
        <div class="quick-settings-head">
          <div>
            <h3>系统配置</h3>
            <p class="muted">配置验证码发信邮箱和“联系我们”图片</p>
          </div>
          <div class="quick-settings-actions">
            <RouterLink class="btn" to="/admin/email">邮箱配置</RouterLink>
            <RouterLink class="btn btn-ghost" to="/admin/contact">联系图片</RouterLink>
          </div>
        </div>
      </div>

      <div class="card settle-card">
        <div>
          <h3>读时结算</h3>
          <p class="muted">点击后会立即把所有到期的每24小时收益入账。</p>
        </div>
        <button class="btn" type="button" :disabled="settling" @click="settleAll">
          {{ settling ? '结算中...' : '结算全部到期收益' }}
        </button>
      </div>
    </template>

    <EmptyState v-else text="统计数据加载失败" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { adminSettle, getAdminStats } from '../../api'
import EmptyState from '../../components/EmptyState.vue'
import { formatPoints } from '../../utils/format'
import { levelLabel } from '../../utils/levels'
import { showToast } from '../../utils/toast'

const stats = ref(null)
const loading = ref(true)
const settling = ref(false)

async function load() {
  loading.value = true
  try {
    stats.value = await getAdminStats()
  } catch {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}

async function settleAll() {
  if (settling.value) return
  settling.value = true
  try {
    const result = await adminSettle()
    showToast(
      result.credited_rewards > 0
        ? `已结算 ${result.credited_rewards} 条到期收益`
        : '没有到期的收益需要结算',
      'success'
    )
    await load()
  } catch {
    // 拦截器已提示
  } finally {
    settling.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.stat-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 14px;
}

.stat-card span {
  color: var(--muted);
  font-size: 12px;
}

.stat-card strong {
  font-size: 22px;
}

.stat-card small {
  color: var(--muted);
  font-size: 11px;
}

.span-2 {
  grid-column: span 2;
}

.leaders-card {
  margin-top: 12px;
}

.leaders-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 4px;
}

.leaders-head h3 {
  margin: 0;
  font-size: 16px;
}

.leaders-tip {
  margin: 0 0 8px;
  font-size: 11px;
}

.leader-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 0;
  border-bottom: 1px solid var(--border);
}

.leader-row:last-child {
  border-bottom: 0;
}

.leader-rank {
  display: grid;
  flex: 0 0 auto;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--bg);
  color: var(--muted);
  font-size: 11px;
  font-weight: 700;
}

.leader-rank.top {
  background: var(--primary-soft);
  color: var(--primary);
}

.leader-row strong {
  font-size: 14px;
}

.leader-meta {
  margin-top: 2px;
  font-size: 11px;
}

.leader-counts {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
  color: var(--muted);
  font-size: 11px;
  white-space: nowrap;
}

.settle-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 12px;
  margin-top: 12px;
}

.review-card {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 12px;
  margin-top: 12px;
}

.review-card h3 {
  margin: 0 0 4px;
  font-size: 16px;
}

.review-card p {
  margin: 0;
  line-height: 1.6;
}

.review-card .btn {
  width: auto;
  min-height: 38px;
  padding: 8px 14px;
  font-size: 13px;
}

.quick-settings-card {
  margin-top: 12px;
}

.quick-settings-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.quick-settings-head h3 {
  margin: 0 0 4px;
  font-size: 16px;
}

.quick-settings-head p {
  margin: 0;
  line-height: 1.6;
}

.quick-settings-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.quick-settings-actions .btn {
  width: auto;
  min-height: 38px;
  padding: 8px 14px;
  font-size: 13px;
}

.settle-card h3 {
  margin: 0 0 4px;
  font-size: 16px;
}

.settle-card p {
  margin: 0;
  line-height: 1.6;
}

.settle-card .btn {
  width: auto;
  min-height: 38px;
  padding: 8px 14px;
  font-size: 13px;
}
</style>

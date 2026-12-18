import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'
import { showToast } from '../utils/toast'

const routes = [
  { path: '/login', component: () => import('../views/Login.vue'), meta: { public: true, title: '登录' } },
  { path: '/register', component: () => import('../views/Register.vue'), meta: { public: true, title: '注册' } },
  { path: '/', component: () => import('../views/Home.vue'), meta: { tab: true, title: '首页' } },
  { path: '/tasks', component: () => import('../views/Tasks.vue'), meta: { tab: true, title: '积分计划' } },
  { path: '/tasks/:id', component: () => import('../views/TaskDetail.vue'), props: true, meta: { title: '计划详情' } },
  { path: '/orders', component: () => import('../views/Orders.vue'), meta: { title: '我的订单' } },
  { path: '/orders/:id', component: () => import('../views/OrderDetail.vue'), props: true, meta: { title: '订单详情' } },
  { path: '/wallet', component: () => import('../views/Wallet.vue'), meta: { title: '我的积分' } },
  { path: '/mall', component: () => import('../views/Mall.vue'), meta: { tab: true, title: '积分商城' } },
  { path: '/mall/orders', component: () => import('../views/MallOrders.vue'), meta: { title: '兑换记录' } },
  { path: '/mall/:id', component: () => import('../views/MallDetail.vue'), props: true, meta: { title: '商品详情' } },
  { path: '/contact', component: () => import('../views/Contact.vue'), meta: { title: '联系我们' } },
  { path: '/addresses', component: () => import('../views/Addresses.vue'), meta: { title: '我的地址' } },
  { path: '/addresses/new', component: () => import('../views/AddressEdit.vue'), meta: { title: '新增地址' } },
  { path: '/addresses/:id/edit', component: () => import('../views/AddressEdit.vue'), props: true, meta: { title: '编辑地址' } },
  { path: '/invite', component: () => import('../views/Invite.vue'), meta: { title: '邀请好友' } },
  { path: '/settings', component: () => import('../views/Settings.vue'), meta: { title: '个人资料与安全' } },
  { path: '/me', component: () => import('../views/Me.vue'), meta: { tab: true, title: '我的' } },
  {
    path: '/admin',
    component: () => import('../views/admin/AdminLayout.vue'),
    meta: { admin: true, title: '管理后台' },
    children: [
      { path: '', component: () => import('../views/admin/AdminDashboard.vue'), meta: { title: '管理概览' } },
      { path: 'users', component: () => import('../views/admin/AdminUsers.vue'), meta: { title: '用户管理' } },
      { path: 'wallet', component: () => import('../views/admin/AdminWallet.vue'), meta: { title: '充值提现审核' } },
      { path: 'tasks', component: () => import('../views/admin/AdminTasks.vue'), meta: { title: '计划管理' } },
      { path: 'products', component: () => import('../views/admin/AdminProducts.vue'), meta: { title: '商品管理' } },
      { path: 'announcements', component: () => import('../views/admin/AdminAnnouncements.vue'), meta: { title: '公告管理' } },
      { path: 'contact', component: () => import('../views/admin/AdminContact.vue'), meta: { title: '联系我们设置' } },
      { path: 'email', component: () => import('../views/admin/AdminEmail.vue'), meta: { title: '邮箱配置' } }
    ]
  },
  { path: '/announcements', component: () => import('../views/Announcements.vue'), meta: { title: '公告资讯' } },
  { path: '/announcements/:id', component: () => import('../views/AnnouncementDetail.vue'), props: true, meta: { title: '资讯详情' } },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

router.beforeEach(async (to) => {
  if (to.meta.public) return true

  const userStore = useUserStore()
  if (!userStore.token) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (!userStore.user) {
    try {
      await userStore.fetchMe()
    } catch {
      return { path: '/login', query: { redirect: to.fullPath } }
    }
  }
  if (to.meta.admin && !userStore.user?.is_admin) {
    showToast('需要管理员权限', 'error')
    return { path: '/' }
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · 积分星球` : '积分星球'
})

export default router

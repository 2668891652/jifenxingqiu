import request from './request'

// 认证
export const login = (data) => request.post('/auth/login', data)
export const register = (data) => request.post('/auth/register', data)
export const sendEmailCode = (data) => request.post('/auth/email-code', data)
export const sendChangePasswordCode = () => request.post('/auth/change-password-code')
export const getMe = () => request.get('/auth/me')
export const updateMe = (data) => request.put('/auth/me', data)
export const changePassword = (data) => request.put('/auth/password', data)
export const setPaymentPassword = (data) => request.put('/auth/payment-password', data)
export const verifyIdentity = (data) => request.post('/auth/identity', data)

// 收货地址
export const getAddresses = () => request.get('/addresses')
export const getAddress = (id) => request.get(`/addresses/${id}`)
export const createAddress = (data) => request.post('/addresses', data)
export const updateAddress = (id, data) => request.put(`/addresses/${id}`, data)
export const deleteAddress = (id) => request.delete(`/addresses/${id}`)
export const setDefaultAddress = (id) => request.post(`/addresses/${id}/default`)

// 邀请好友
export const getInviteInfo = () => request.get('/invite/info')

// 管理后台
export const getAdminStats = () => request.get('/admin/stats')
export const adminSettle = () => request.post('/admin/settle')
export const getAdminUsers = (params) => request.get('/admin/users', { params })
export const updateAdminUserStatus = (id, data) => request.put(`/admin/users/${id}/status`, data)
export const revokeAdminUserIdentity = (id) => request.post(`/admin/users/${id}/identity/revoke`)
export const getAdminUserTeam = (id) => request.get(`/admin/users/${id}/team`)
export const updateAdminUserLevel = (id, data) => request.put(`/admin/users/${id}/level`, data)
export const adjustAdminUserPoints = (id, data) => request.post(`/admin/users/${id}/points`, data)
export const getAdminWalletRequests = (params) => request.get('/admin/wallet/requests', { params })
export const approveAdminWalletRequest = (id) => request.post(`/admin/wallet/requests/${id}/approve`)
export const rejectAdminWalletRequest = (id, data) => request.post(`/admin/wallet/requests/${id}/reject`, data)
export const getAdminTasks = (params) => request.get('/admin/tasks', { params })
export const createAdminTask = (data) => request.post('/admin/tasks', data)
export const updateAdminTask = (id, data) => request.put(`/admin/tasks/${id}`, data)
export const getAdminProducts = (params) => request.get('/admin/products', { params })
export const createAdminProduct = (data) => request.post('/admin/products', data)
export const updateAdminProduct = (id, data) => request.put(`/admin/products/${id}`, data)
export const getAdminAnnouncements = (params) => request.get('/admin/announcements', { params })
export const createAdminAnnouncement = (data) => request.post('/admin/announcements', data)
export const updateAdminAnnouncement = (id, data) => request.put(`/admin/announcements/${id}`, data)
export const deleteAdminAnnouncement = (id) => request.delete(`/admin/announcements/${id}`)
export const getAdminContact = () => request.get('/admin/contact')
export const updateAdminContact = (data) => request.put('/admin/contact', data)
export const getAdminEmailSettings = () => request.get('/admin/email-settings')
export const updateAdminEmailSettings = (data) => request.put('/admin/email-settings', data)
export const testAdminEmailSettings = (data = {}) => request.post('/admin/email-settings/test', data)
export const getAdminRechargePrompt = () => request.get('/admin/recharge-prompt')
export const updateAdminRechargePrompt = (data) => request.put('/admin/recharge-prompt', data)

// 钱包
export const getWallet = () => request.get('/wallet')
export const getWalletRequests = (params) => request.get('/wallet/requests', { params })
export const getWalletTransactions = (params) => request.get('/wallet/transactions', { params })
export const rechargeWallet = (data) => request.post('/wallet/recharge', data)
export const withdrawWallet = (data) => request.post('/wallet/withdraw', data)
export const transferWallet = (data) => request.post('/wallet/transfer', data)
export const getFragmentGiftOptions = () => request.get('/fragments/gift-options')
export const giftExperiencePlan = (data) => request.post('/fragments/gift', data)

// 积分计划
export const getTasks = (params) => request.get('/tasks', { params })
export const getTaskTags = () => request.get('/tasks/tags')
export const getTask = (id) => request.get(`/tasks/${id}`)
export const subscribeTask = (id, data) => request.post(`/tasks/${id}/subscribe`, data)

// 订单
export const getOrders = (params) => request.get('/orders', { params })
export const getOrder = (id) => request.get(`/orders/${id}`)

// 积分商城
export const getProducts = (params) => request.get('/mall/products', { params })
export const getProduct = (id) => request.get(`/mall/products/${id}`)
export const exchangeProduct = (id, data) => request.post(`/mall/products/${id}/exchange`, data)
export const getMallOrders = (params) => request.get('/mall/orders', { params })

// 内容
export const getHome = () => request.get('/content/home')
export const getContactImage = () => request.get('/content/contact')
export const getAnnouncements = (params) => request.get('/content/announcements', { params })
export const getPopupAnnouncements = () => request.get('/content/announcements/popup')
export const getAnnouncement = (id) => request.get(`/content/announcements/${id}`)

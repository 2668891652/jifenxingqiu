import { onUnmounted, ref } from 'vue'
import { isValidEmail, normalizeEmail } from '../utils/email'
import { showToast } from '../utils/toast'

export function useEmailCode({ getEmail, sendRequest, onCode }) {
  const sending = ref(false)
  const seconds = ref(0)
  let timer = null

  function startCountdown(total) {
    if (timer) clearInterval(timer)
    seconds.value = Math.max(0, Number(total) || 0)
    if (seconds.value <= 0) return
    timer = setInterval(() => {
      seconds.value -= 1
      if (seconds.value <= 0 && timer) {
        clearInterval(timer)
        timer = null
      }
    }, 1000)
  }

  async function send() {
    if (sending.value || seconds.value > 0) return
    const email = normalizeEmail(getEmail())
    if (!isValidEmail(email)) {
      showToast('请输入正确的邮箱', 'error')
      return
    }
    sending.value = true
    try {
      const data = await sendRequest(email)
      if (data?.dev_code) {
        if (onCode) onCode(data.dev_code)
        showToast(`开发模式验证码：${data.dev_code}（已自动填入）`, 'success')
      } else {
        showToast('验证码已发送，请查收邮箱', 'success')
      }
      startCountdown(data?.resend_after || 60)
    } catch {
      // 拦截器已提示
    } finally {
      sending.value = false
    }
  }

  onUnmounted(() => {
    if (timer) clearInterval(timer)
  })

  return { sending, seconds, send }
}

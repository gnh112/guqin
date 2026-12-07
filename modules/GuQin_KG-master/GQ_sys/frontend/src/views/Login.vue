<template>
  <div class="login-page">
    <div class="login-container card">
      <h2>{{ showForgotPassword ? '重置密码' : (isLogin ? '登录' : '注册') }}</h2>
      
      <!-- 登录/注册表单 -->
      <form v-if="!showForgotPassword" @submit.prevent="handleSubmit" class="login-form">
        <div class="form-group">
          <label for="username">账户</label>
          <input
            type="text"
            id="username"
            v-model="form.username"
            class="form-control"
            required
          />
        </div>
        <div class="form-group" v-if="!isLogin">
          <label for="nickname">用户名</label>
          <input
            type="text"
            id="nickname"
            v-model="form.nickname"
            class="form-control"
            required
          />
        </div>
        
        <div class="form-group" v-if="!isLogin">
          <label for="email">邮箱</label>
          <input
            type="email"
            id="email"
            v-model="form.email"
            class="form-control"
            required
          />
        </div>
        
        <div class="form-group">
          <label for="password">密码</label>
          <input
            type="password"
            id="password"
            v-model="form.password"
            class="form-control"
            required
          />
        </div>

        <div class="form-group" v-if="!isLogin">
          <label for="confirmPassword">确认密码</label>
          <input
            type="password"
            id="confirmPassword"
            v-model="form.confirmPassword"
            class="form-control"
            required
          />
        </div>

        <div class="form-group">
          <button type="submit" class="btn" :disabled="loading">
            {{ loading ? '处理中...' : (isLogin ? '登录' : '注册') }}
          </button>
        </div>

        <div class="form-group text-center">
          <a href="#" @click.prevent="toggleMode" class="toggle-mode">
            {{ isLogin ? '没有账号？点击注册' : '已有账号？点击登录' }}
          </a>
        </div>

        <div v-if="error" class="error-message">
          {{ error }}
        </div>

        <div v-if="isLogin" class="form-group text-center">
          <a href="#" @click.prevent="startForgotPassword" class="forgot-password-link">
            忘记密码？
          </a>
        </div>
      </form>

      <!-- 忘记密码表单 -->
      <form v-else @submit.prevent="resetPassword" class="forgot-password-form">
        <div v-if="forgotPasswordStep === 1" class="form-group">
          <label for="resetEmail">输入注册时的邮箱地址</label>
          <div class="verification-input">
            <input
              type="email"
              id="resetEmail"
              v-model="forgotPasswordForm.email"
              class="form-control"
              required
            />
            <button 
              type="button"
              @click="sendVerificationCode"
              class="send-code-btn"
            >
              发送验证码
            </button>
          </div>
        </div>
        
        <template v-else>
          <div class="form-group">
            <label for="verificationCode">验证码</label>
            <div class="verification-input">
              <input
                type="text"
                id="verificationCode"
                v-model="forgotPasswordForm.verificationCode"
                class="form-control"
                required
              />
              <button 
                type="button"
                @click="sendVerificationCode"
                class="send-code-btn"
                :disabled="countdown > 0"
              >
                {{ countdown > 0 ? `${countdown}秒后重试` : '重新发送' }}
              </button>
            </div>
          </div>
          
          <div class="form-group">
            <label for="newPassword">新密码</label>
            <input
              type="password"
              id="newPassword"
              v-model="forgotPasswordForm.newPassword"
              class="form-control"
              required
            />
          </div>
          
          <div class="form-group">
            <label for="confirmNewPassword">确认新密码</label>
            <input
              type="password"
              id="confirmNewPassword"
              v-model="forgotPasswordForm.confirmNewPassword"
              class="form-control"
              required
            />
          </div>
          
          <div class="form-group">
            <button type="submit" class="btn">重置密码</button>
          </div>
        </template>
        
        <div class="form-group text-center">
          <a href="#" @click.prevent="cancelForgotPassword" class="back-to-login">
            返回登录
          </a>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '../store/user'
import http from '../api/http'
import { ElMessage } from 'element-plus'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const loading = ref(false)
const error = ref('')
const isLogin = ref(route.query.mode !== 'register')

const form = reactive({
  username: '',
  email: '',
  password: '',
  confirmPassword: ''
})

const toggleMode = () => {
  isLogin.value = !isLogin.value
  error.value = ''
  form.username = ''
  form.email = ''
  form.password = ''
  form.confirmPassword = ''
}

const handleSubmit = async () => {
  if (!isLogin.value && form.password != form.confirmPassword) {
    ElMessage.warning('两次输入的密码不一致')
    return
  }

  try {
    loading.value = true
    error.value = ''
    
    if (isLogin.value) {
      // 登录
      const response = await http.post('/login', {
        username: form.username,
        password: form.password
      })
      
      if (response.data.status === 200) {
        // 保存token和用户信息
        ElMessage.success('登录成功')
        localStorage.setItem('token', response.data.access_token)
        await userStore.login({
          username: form.username,
          password: form.password
        })
        const redirectPath = route.query.redirect || '/'
        router.push(redirectPath)
      } else {
        ElMessage.error(response.data.message)
      }
    } else {
      // 注册
      const response = await http.post('/register', {
        username: form.username,
        nickname: form.nickname,
        email: form.email,
        password: form.password,
        role: 'user' // 默认注册为普通用户
      })
      
      if (response.data.status === 201) {
        ElMessage.success('注册成功')
        // 保存token和用户信息
        localStorage.setItem('token', response.data.access_token)
        await userStore.login({
          username: form.username,
          password: form.password
        })
        router.push('/')
      } else {
        ElMessage.error(response.data.message)
      }
    }
  } catch (e) {
    console.error(e)
    if (e.response && e.response.data) {
      ElMessage.error(e.response.data.message)
    } else {
      ElMessage.error(e.message)
    }
    form.password = ''
    if(!isLogin.value){
      form.confirmPassword = ''
    }
  } finally {
    loading.value = false
  }
}

// 添加忘记密码相关的状态
const showForgotPassword = ref(false)
const countdown = ref(0)
const countdownTimer = ref(null)
const forgotPasswordForm = reactive({
  email: '',
  verificationCode: '',
  newPassword: '',
  confirmNewPassword: ''
})
const forgotPasswordStep = ref(1) // 1: 输入邮箱, 2: 输入验证码和新密码

// 添加忘记密码相关的函数
const startForgotPassword = () => {
  showForgotPassword.value = true
  isLogin.value = true
  forgotPasswordStep.value = 1
  forgotPasswordForm.email = ''
  forgotPasswordForm.verificationCode = ''
  forgotPasswordForm.newPassword = ''
  forgotPasswordForm.confirmNewPassword = ''
}

const startCountdown = () => {
  countdown.value = 60
  countdownTimer.value = setInterval(() => {
    countdown.value--
    if (countdown.value <= 0) {
      clearInterval(countdownTimer.value)
      countdownTimer.value = null
    }
  }, 1000)
}

const sendVerificationCode = async () => {
  try {
    // 验证邮箱格式
    if (!forgotPasswordForm.email) {
      ElMessage.warning('请输入邮箱地址')
      return
    }
    
    // 检查邮箱是否已注册
    const checkResponse = await http.post('/check-email', {
      email: forgotPasswordForm.email
    })
    
    if (!checkResponse.data.exists) {
      ElMessage.error('该邮箱未注册')
      return
    }
    
    // 发送验证码
    const response = await http.post('/send-verification', {
      email: forgotPasswordForm.email,
      type: 'reset_password'
    })
    
    if (response.status === 200) {
      ElMessage.success('验证码发送成功')
      startCountdown()
      forgotPasswordStep.value = 2
    }
  } catch (error) {
    ElMessage.warning('发送验证码失败，请稍后重试')
    console.error('发送验证码出错:', error)
  }
}

const resetPassword = async () => {
  try {
    // 验证输入
    if (!forgotPasswordForm.verificationCode) {
      ElMessage.error('请输入验证码')
      return
    }
    if (!forgotPasswordForm.newPassword) {
      ElMessage.warning('请输入新密码')
      return
    }
    if (forgotPasswordForm.newPassword !== forgotPasswordForm.confirmNewPassword) {
      ElMessage.error('两次输入的密码不一致')
      return
    }
    
    // 提交重置密码请求
    const response = await http.post('/reset-password', {
      email: forgotPasswordForm.email,
      verificationCode: forgotPasswordForm.verificationCode,
      newPassword: forgotPasswordForm.newPassword
    })
    
    if (response.status === 200) {
      // 重置成功，返回登录界面
      showForgotPassword.value = false
      ElMessage.success('密码重置成功，请使用新密码登录')
    }
  } catch (error) {
    ElMessage.error('重置密码失败，请检查验证码是否正确')
    console.error('重置密码出错:', error)
  }
}

const cancelForgotPassword = () => {
  showForgotPassword.value = false
  if (countdownTimer.value) {
    clearInterval(countdownTimer.value)
    countdownTimer.value = null
  }
}

// 组件卸载时清理定时器
onUnmounted(() => {
  if (countdownTimer.value) {
    clearInterval(countdownTimer.value)
  }
})
</script>

<style scoped>
.login-page {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 80vh;
}

.login-container {
  width: 100%;
  max-width: 400px;
  padding: 2rem;
}

.login-container h2 {
  text-align: center;
  margin-bottom: 2rem;
  color: #2c3e50;
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-group label {
  display: block;
  margin-bottom: 0.5rem;
  color: #666;
}

.error-message {
  color: #dc3545;
  text-align: center;
  margin-top: 1rem;
}

.text-center {
  text-align: center;
}

.toggle-mode {
  color: #2c3e50;
  text-decoration: none;
}

.toggle-mode:hover {
  text-decoration: underline;
}

button[type="submit"] {
  width: 100%;
}

button[disabled] {
  opacity: 0.7;
  cursor: not-allowed;
}

.forgot-password-link {
  color: #2196F3;
  text-decoration: none;
  font-size: 0.9rem;
}

.forgot-password-link:hover {
  text-decoration: underline;
}

.verification-input {
  display: flex;
  gap: 0.5rem;
}

.verification-input input {
  flex: 1;
}

.send-code-btn {
  white-space: nowrap;
  padding: 0.5rem 1rem;
  background: #2196F3;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.send-code-btn:hover:not(:disabled) {
  background: #1976D2;
}

.send-code-btn:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.back-to-login {
  color: #666;
  text-decoration: none;
  font-size: 0.9rem;
}

.back-to-login:hover {
  text-decoration: underline;
}

.forgot-password-form h3 {
  text-align: center;
  margin-bottom: 1.5rem;
  color: #2c3e50;
}
</style> 
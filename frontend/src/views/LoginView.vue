<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const username = ref('demo')
const password = ref('demo123')
const loading = ref(false)
const err = ref('')

onMounted(() => {
  if (auth.token) {
    router.replace(typeof route.query.redirect === 'string' ? route.query.redirect : '/templates')
  }
})

async function onSubmit() {
  err.value = ''
  loading.value = true
  try {
    await auth.login(username.value.trim(), password.value)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/templates'
    router.replace(redirect)
  } catch {
    err.value = '登录失败，请检查用户名与密码'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="login-square" aria-hidden="true">
      <ul>
        <li v-for="i in 5" :key="`sq-${i}`" />
      </ul>
    </div>
    <div class="login-circle" aria-hidden="true">
      <ul>
        <li v-for="i in 5" :key="`ci-${i}`" />
      </ul>
    </div>

    <div class="login-container">
      <div class="login-tit">登录</div>
      <form class="login-form" @submit.prevent="onSubmit">
        <input
          v-model="username"
          type="text"
          placeholder="账号"
          autocomplete="username"
          required
        />
        <input
          v-model="password"
          type="password"
          placeholder="密码"
          autocomplete="current-password"
          required
        />
        <p v-if="err" class="login-err">{{ err }}</p>
        <button type="submit" :disabled="loading">
          {{ loading ? '登录中…' : '登录' }}
        </button>
      </form>
      <span class="login-foot">
        没有账号？<a href="#" class="login-link" @click.prevent>去注册</a>
      </span>
      <span class="login-demo">演示：<strong>demo</strong> / <strong>demo123</strong></span>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  position: relative;
  z-index: 0;
  min-height: 100vh;
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
  background: linear-gradient(200deg, #e3c5eb, #a9c1ed);
  overflow: hidden;
}

.login-square,
.login-circle {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  overflow: hidden;
}

.login-container {
  position: relative;
  z-index: 1;
  background-color: #fff;
  border-radius: 15px;
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 350px;
  min-height: 500px;
  box-sizing: border-box;
  padding-bottom: 28px;
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.1);
}

.login-tit {
  font-size: 26px;
  margin: 65px auto 70px auto;
  color: #1e293b;
  font-weight: 600;
}

.login-form {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 100%;
}

.login-form input {
  width: 280px;
  height: 30px;
  text-indent: 8px;
  border: none;
  border-bottom: 1px solid #ddd;
  margin: 12px auto;
  outline: none;
  font-size: 14px;
  background: transparent;
  color: #0f172a;
  box-sizing: border-box;
}

.login-form input::placeholder {
  color: #94a3b8;
}

.login-err {
  width: 280px;
  margin: 0 auto 8px;
  font-size: 13px;
  color: #dc2626;
  text-align: center;
}

.login-form button {
  width: 280px;
  height: 40px;
  margin: 35px auto 40px auto;
  border: none;
  background: linear-gradient(-200deg, #fac0e7, #aac2ee);
  background-size: 200% 200%;
  color: #fff;
  letter-spacing: 8px;
  border-radius: 10px;
  font-weight: bold;
  cursor: pointer;
  transition: 0.5s;
}

.login-form button:hover:not(:disabled) {
  background: linear-gradient(-200deg, #aac2ee, #fac0e7);
  background-position-x: 100%;
}

.login-form button:disabled {
  opacity: 0.65;
  cursor: not-allowed;
  letter-spacing: 4px;
}

.login-foot {
  font-size: 14px;
  line-height: 1.5;
  color: #64748b;
  text-align: center;
}

.login-link {
  color: plum;
  text-decoration: none;
}

.login-link:hover {
  text-decoration: underline;
}

.login-demo {
  margin-top: 10px;
  font-size: 12px;
  color: #94a3b8;
  text-align: center;
  padding: 0 24px;
}

.login-demo strong {
  color: plum;
  font-weight: 600;
}

.login-square :deep(ul),
.login-circle :deep(ul) {
  position: relative;
  width: 100%;
  height: 100%;
  margin: 0;
  padding: 0;
}

.login-square :deep(li),
.login-circle :deep(li) {
  position: absolute;
  border: 1px solid #fff;
  background-color: #fff;
  width: 30px;
  height: 30px;
  list-style: none;
  opacity: 0;
}

.login-square :deep(li) {
  top: 40vh;
  left: 60vw;
  animation: login-square 10s linear infinite;
}

.login-square :deep(li:nth-child(2)) {
  top: 80vh;
  left: 10vw;
  animation-delay: 2s;
}

.login-square :deep(li:nth-child(3)) {
  top: 80vh;
  left: 85vw;
  animation-delay: 4s;
}

.login-square :deep(li:nth-child(4)) {
  top: 10vh;
  left: 70vw;
  animation-delay: 6s;
}

.login-square :deep(li:nth-child(5)) {
  top: 10vh;
  left: 10vw;
  animation-delay: 8s;
}

.login-circle :deep(li) {
  bottom: 0;
  left: 15vw;
  animation: login-circle 10s linear infinite;
}

.login-circle :deep(li:nth-child(2)) {
  left: 35vw;
  animation-delay: 2s;
}

.login-circle :deep(li:nth-child(3)) {
  left: 55vw;
  animation-delay: 6s;
}

.login-circle :deep(li:nth-child(4)) {
  left: 75vw;
  animation-delay: 4s;
}

.login-circle :deep(li:nth-child(5)) {
  left: 90vw;
  animation-delay: 8s;
}

@keyframes login-square {
  0% {
    transform: scale(0) rotateY(0deg);
    opacity: 1;
  }
  100% {
    transform: scale(5) rotateY(1000deg);
    opacity: 0;
  }
}

@keyframes login-circle {
  0% {
    transform: scale(0) rotate(0deg);
    opacity: 1;
    bottom: 0;
    border-radius: 0;
  }
  100% {
    transform: scale(5) rotate(1000deg);
    opacity: 0;
    bottom: 90vh;
    border-radius: 50%;
  }
}
</style>

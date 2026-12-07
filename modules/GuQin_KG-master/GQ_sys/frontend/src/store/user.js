import { defineStore } from 'pinia'
import http from '../api/http'

export const useUserStore = defineStore('user', {
    state: () => ({
        user: null,
        token: localStorage.getItem('token') || null,
        isAuthenticated: false,
        isInitialized: false
    }),
    
    getters: {
        currentUser: (state) => state.user,
        isLoggedIn: (state) => state.isAuthenticated
    },
    
    actions: {
        async initializeStore() {
            if (this.isInitialized) return
            
            const token = localStorage.getItem('token')
            if (token) {
                try {
                    const user = await this.fetchUserProfile()
                    if (user) {
                        this.token = token
                        this.user = user
                        this.isAuthenticated = true
                    }
                } catch (error) {
                    console.error('初始化store时发生错误:', error)
                    this.logout()
                }
            }
            this.isInitialized = true
        },
        
        async login(credentials) {
            try {
                const response = await http.post('/login', credentials)
                const { access_token, user } = response.data
                
                this.token = access_token
                this.user = user
                this.isAuthenticated = true
                
                localStorage.setItem('token', access_token)
                return true
            } catch (error) {
                console.error('登录失败:', error)
                return false
            }
        },
        
        async logout() {
            try {
                if (this.isAuthenticated) {
                    await http.post('/logout')
                }
            } catch (error) {
                console.error('登出时发生错误:', error)
            } finally {
                this.token = null
                this.user = null
                this.isAuthenticated = false
                localStorage.removeItem('token')
            }
        },
        
        async fetchUserProfile() {
            try {
                const response = await http.get('/user/profile')
                if (response.data && response.data.status === 200 && response.data.user) {
                    return response.data.user
                }
                return null
            } catch (error) {
                console.error('获取用户信息失败:', error)
                return null
            }
        }
    }
}) 
import axios from 'axios'

const http = axios.create({
    baseURL: 'http://localhost:5000/api',
    timeout: 10000,
    withCredentials: false,
    headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
})

// 请求拦截器
http.interceptors.request.use(
    config => {
        const token = localStorage.getItem('token')
        if (token) {
            config.headers.Authorization = `Bearer ${token}`
        }
        return config
    },
    error => {
        return Promise.reject(error)
    }
)

// 响应拦截器
http.interceptors.response.use(
    response => {
        return response
    },
    error => {
        if (error.response) {
            // 处理服务器返回的错误
            switch (error.response.status) {
                case 401:
                    // 未授权，清除token并跳转到登录页
                    localStorage.removeItem('token')
                    window.location.href = '/login'
                    break
                case 403:
                    // 权限不足
                    console.error('权限不足')
                    break
                case 500:
                    // 服务器错误
                    console.error('服务器错误')
                    break
                default:
                    console.error(error.response.data.message || '请求失败')
            }
        } else if (error.request) {
            // 请求发出但没有收到响应
            console.error('服务器无响应')
        } else {
            // 请求配置出错
            console.error('请求配置错误:', error.message)
        }
        return Promise.reject(error)
    }
)

export default http
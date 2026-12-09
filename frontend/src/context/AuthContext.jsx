import { createContext, useContext, useState } from 'react'
import { apiRequest } from '../api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem('responsigap_token'))
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem('responsigap_user')
      return saved ? JSON.parse(saved) : null
    } catch {
      return null
    }
  })

  async function login(username, password) {
    const res = await apiRequest('/api/auth/login', {
      method: 'POST',
      body: { username, password },
    })
    localStorage.setItem('responsigap_token', res.token)
    localStorage.setItem('responsigap_user', JSON.stringify(res.user))
    setToken(res.token)
    setUser(res.user)
    return res.user
  }

  function logout() {
    localStorage.removeItem('responsigap_token')
    localStorage.removeItem('responsigap_user')
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ token, user, isAuthenticated: Boolean(token && user), login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}

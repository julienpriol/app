import { createContext, useContext, useState, useEffect } from 'react';
import { authAPI } from './api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [requires2FA, setRequires2FA] = useState(false);

  useEffect(() => {
    const checkAuth = async () => {
      if (token) {
        try {
          const response = await authAPI.getMe();
          setUser(response.data);
        } catch (error) {
          if (error.response?.status === 403) {
            setRequires2FA(true);
          } else {
            localStorage.removeItem('token');
            localStorage.removeItem('user');
            setToken(null);
            setUser(null);
          }
        }
      }
      setLoading(false);
    };
    checkAuth();
  }, [token]);

  const login = async (email, password, totpCode = null) => {
    const response = await authAPI.login({ email, password, totp_code: totpCode });
    const { access_token, user: userData, requires_2fa } = response.data;
    
    localStorage.setItem('token', access_token);
    setToken(access_token);
    
    if (requires_2fa) {
      setRequires2FA(true);
      return { requires2FA: true, user: userData };
    }
    
    localStorage.setItem('user', JSON.stringify(userData));
    setUser(userData);
    setRequires2FA(false);
    
    return { requires2FA: false, user: userData };
  };

  const verify2FA = async (code) => {
    const response = await authAPI.verify2FA({ totp_code: code });
    const { access_token, user: userData } = response.data;
    
    localStorage.setItem('token', access_token);
    localStorage.setItem('user', JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    setRequires2FA(false);
    
    return userData;
  };

  const register = async (email, password, name) => {
    const response = await authAPI.register({ email, password, name });
    const { access_token, user: userData } = response.data;
    
    localStorage.setItem('token', access_token);
    localStorage.setItem('user', JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    
    return userData;
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setToken(null);
    setUser(null);
    setRequires2FA(false);
  };

  return (
    <AuthContext.Provider value={{ 
      user, 
      loading, 
      login, 
      register, 
      logout, 
      verify2FA,
      requires2FA,
      setRequires2FA,
      isAuthenticated: !!token && !requires2FA 
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

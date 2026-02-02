import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authAPI } from './api';
import { deriveKey, setSessionKey, clearSessionKey } from './encryption';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState(localStorage.getItem('token'));
  const [requires2FA, setRequires2FA] = useState(false);
  const [encryptionReady, setEncryptionReady] = useState(false);

  const setupEncryption = useCallback(async (masterPassword, userId) => {
    try {
      // Use userId as salt for key derivation
      const key = await deriveKey(masterPassword, userId);
      setSessionKey(key, userId);
      setEncryptionReady(true);
    } catch (error) {
      console.error('Failed to setup encryption:', error);
      setEncryptionReady(false);
    }
  }, []);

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
      // Store password temporarily for encryption setup after 2FA
      sessionStorage.setItem('temp_pwd', password);
      return { requires2FA: true, user: userData };
    }
    
    localStorage.setItem('user', JSON.stringify(userData));
    setUser(userData);
    setRequires2FA(false);
    
    // Setup client-side encryption
    await setupEncryption(password, userData.id);
    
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
    
    // Setup encryption with stored password
    const tempPwd = sessionStorage.getItem('temp_pwd');
    if (tempPwd) {
      await setupEncryption(tempPwd, userData.id);
      sessionStorage.removeItem('temp_pwd');
    }
    
    return userData;
  };

  const register = async (email, password, name) => {
    const response = await authAPI.register({ email, password, name });
    const { access_token, user: userData } = response.data;
    
    localStorage.setItem('token', access_token);
    localStorage.setItem('user', JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
    
    // Setup client-side encryption
    await setupEncryption(password, userData.id);
    
    return userData;
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    sessionStorage.removeItem('temp_pwd');
    clearSessionKey();
    setToken(null);
    setUser(null);
    setRequires2FA(false);
    setEncryptionReady(false);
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
      encryptionReady,
      setupEncryption,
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

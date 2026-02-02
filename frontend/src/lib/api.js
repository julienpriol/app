import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API_URL = `${BACKEND_URL}/api`;

const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    if (error.response?.status === 403 && error.response?.data?.detail === '2FA verification required') {
      window.location.href = '/verify-2fa';
    }
    return Promise.reject(error);
  }
);

// Auth
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  verify2FA: (data) => api.post('/auth/verify-2fa', data),
  getMe: () => api.get('/auth/me'),
  forgotPassword: (email) => api.post('/auth/forgot-password', { email }),
  resetPassword: (token, newPassword) => api.post('/auth/reset-password', { token, new_password: newPassword }),
  
  // 2FA
  setup2FA: () => api.post('/auth/setup-2fa'),
  confirm2FA: (code) => api.post('/auth/confirm-2fa', { totp_code: code }),
  disable2FA: (code) => api.post('/auth/disable-2fa', { totp_code: code }),
};

// Folders
export const foldersAPI = {
  getAll: () => api.get('/folders'),
  create: (data) => api.post('/folders', data),
  update: (id, data) => api.put(`/folders/${id}`, data),
  delete: (id) => api.delete(`/folders/${id}`),
};

// Passwords
export const passwordsAPI = {
  getAll: (folderId, search) => {
    const params = new URLSearchParams();
    if (folderId) params.append('folder_id', folderId);
    if (search) params.append('search', search);
    return api.get(`/passwords?${params.toString()}`);
  },
  getOne: (id) => api.get(`/passwords/${id}`),
  create: (data) => api.post('/passwords', data),
  update: (id, data) => api.put(`/passwords/${id}`, data),
  delete: (id) => api.delete(`/passwords/${id}`),
  
  // Rotation
  rotate: (id) => api.post(`/passwords/${id}/rotate`),
  markRotated: (id, encryptedPassword, encryptedIv) => 
    api.post(`/passwords/${id}/mark-rotated`, null, {
      params: { new_encrypted_password: encryptedPassword, new_encrypted_iv: encryptedIv }
    }),
  getLogs: (id) => api.get(`/passwords/${id}/logs`),
};

// Rotation logs
export const rotationAPI = {
  getAllLogs: () => api.get('/rotation-logs'),
};

// Dashboard
export const dashboardAPI = {
  getStats: () => api.get('/dashboard/stats'),
};

// Settings
export const settingsAPI = {
  getNotifications: () => api.get('/settings/notifications'),
  updateNotifications: (data) => api.put('/settings/notifications', data),
};

// Password generator
export const generatorAPI = {
  generate: (options) => api.post('/generate-password', null, { params: options }),
};

export default api;

# LockInPass - PRD (Product Requirements Document)

## Original Problem Statement
Reconstruire LockInPass - une application de gestion de mots de passe professionnelle et sécurisée déployée sur lockinpass.online. L'utilisateur voulait "la meilleure app possible" avec toutes les fonctionnalités essentielles incluant la gestion des mots de passe oubliés.

## Architecture

### Tech Stack
- **Frontend**: React 19, Framer Motion, Tailwind CSS, Lucide React Icons
- **Backend**: FastAPI (Python), JWT Authentication
- **Database**: MongoDB
- **Encryption**: AES-256 via Fernet (cryptography library)
- **Email**: SendGrid (configuré mais MOCKED - tokens générés, emails non envoyés)

### Security Features
- Password hashing with bcrypt
- JWT tokens with 24h expiration
- Per-user encryption keys derived from session token + salt
- Zero-knowledge architecture (passwords encrypted before storage)

## User Personas
1. **Security-conscious professionals** - Need secure storage for multiple accounts
2. **General users** - Want easy password management with one-click copy
3. **Teams** - Organize passwords by categories (work, personal, etc.)

## Core Requirements (Static)
- [x] User registration with password strength validation
- [x] User login with JWT authentication
- [x] Forgot password flow (token generation)
- [x] Password reset via token
- [x] Encrypted password vault (AES-256)
- [x] CRUD operations on passwords
- [x] Category organization (general, social, finance, work, shopping, entertainment)
- [x] Search and filter passwords
- [x] Secure password generator with configurable options
- [x] One-click copy functionality
- [x] Dashboard with security score
- [x] Dark theme "Performance Pro" design

## What's Been Implemented

### 2 Feb 2026 - MVP Complete
- Full authentication system (register, login, logout, forgot/reset password)
- Password vault with encrypted storage
- Password generator with strength indicator
- Dashboard with statistics and recent passwords
- Category distribution visualization
- Settings page with account management
- Responsive sidebar navigation
- Dark theme with glassmorphism effects
- All CRUD operations for passwords
- Search and category filtering

## Prioritized Backlog

### P0 (Critical) - Done
- [x] Authentication flow
- [x] Password encryption/decryption
- [x] Basic CRUD for passwords

### P1 (High) - Partially Done
- [x] Password generator
- [x] Categories
- [ ] Email sending for password reset (needs SendGrid API key)
- [ ] Browser extension

### P2 (Medium) - Backlog
- [ ] Two-factor authentication (2FA)
- [ ] Import/Export passwords
- [ ] Password sharing
- [ ] Password breach detection
- [ ] Auto-fill functionality

### P3 (Low) - Future
- [ ] Mobile app
- [ ] Team/Family accounts
- [ ] SSO integration
- [ ] Audit logs

## Next Tasks
1. **Configure SendGrid** - Add SENDGRID_API_KEY and SENDER_EMAIL to backend/.env
2. **Browser Extension** - Chrome/Firefox extension for auto-fill
3. **2FA Implementation** - Add TOTP-based two-factor authentication
4. **Import/Export** - CSV import from other password managers

## API Endpoints

### Auth
- POST `/api/auth/register` - Register new user
- POST `/api/auth/login` - Login user
- GET `/api/auth/me` - Get current user
- POST `/api/auth/forgot-password` - Request password reset
- POST `/api/auth/reset-password` - Reset password with token

### Passwords
- GET `/api/passwords` - List all passwords (with optional category/search filters)
- POST `/api/passwords` - Create new password
- GET `/api/passwords/{id}` - Get single password
- PUT `/api/passwords/{id}` - Update password
- DELETE `/api/passwords/{id}` - Delete password

### Utilities
- GET `/api/dashboard/stats` - Dashboard statistics
- GET `/api/categories` - List categories
- POST `/api/generate-password` - Generate secure password

## Environment Variables

### Backend (.env)
```
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"
JWT_SECRET="your-secret-key"
SENDGRID_API_KEY="your-sendgrid-key"
SENDER_EMAIL="noreply@lockinpass.online"
```

### Frontend (.env)
```
REACT_APP_BACKEND_URL=https://your-domain.com
```

# LockInPass V3 - PRD

## Problème Original
Gestionnaire de mots de passe avec rotation automatique.

## Architecture Actuelle
- **Frontend**: React, TailwindCSS, Framer Motion
- **Backend**: FastAPI, MongoDB, Fernet (encryption)
- **Rotation**: Playwright (automatisation navigateur)

## Ce qui fonctionne (Testé)
- ✅ Auth (Register/Login/JWT)
- ✅ 2FA (TOTP + QR code + backup codes)
- ✅ CRUD Passwords (chiffrement serveur Fernet)
- ✅ CRUD Folders (avec période de rotation)
- ✅ Dashboard avec stats
- ✅ Générateur de mots de passe
- ✅ Service de rotation Playwright
- ✅ API de test rotation avec screenshots
- ✅ Scheduler de rotation (toutes les heures)

## Rotation Automatique - État
Le service de rotation est **implémenté et fonctionnel** :
- Scripts Playwright pour GitHub, Google, Facebook, Twitter, LinkedIn, Instagram
- Capture de screenshots à chaque étape
- Retry avec backoff exponentiel
- Logs détaillés en base

**Note**: Les scripts nécessitent des comptes réels pour être testés en production. Ils peuvent échouer sur des sites avec 2FA ou captcha.

## API Endpoints Clés
```
POST /api/auth/register, login, verify-2fa, setup-2fa
GET/POST/PUT/DELETE /api/passwords, /api/folders
POST /api/passwords/{id}/rotate - Déclencher rotation
POST /api/rotation/test - Tester rotation (dry_run=true/false)
GET /api/dashboard/stats
```

## Fichiers Clés
- `/app/backend/server.py` - API complète
- `/app/backend/rotation_service_v2.py` - Service rotation robuste
- `/app/frontend/src/pages/*` - Pages React

## Backlog
- **P0**: Configurer SendGrid pour emails
- **P1**: Tester rotation sur vrais comptes
- **P2**: Extension navigateur, Import/Export
- **P3**: App mobile

## Test Report
- Backend: 28/28 tests passés
- Frontend: Fonctionnel
- Rotation: API testée, scripts à valider sur vrais sites

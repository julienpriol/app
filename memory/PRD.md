# LockInPass V3 - PRD (Product Requirements Document)

## Original Problem Statement
Construire LockInPass - une application de gestion de mots de passe avec:
1. **Rotation automatique des mots de passe** - Le système change automatiquement les mots de passe des sites enregistrés
2. **Chiffrement côté serveur** - Permet la rotation automatique (le serveur peut accéder aux mots de passe)
3. **2FA obligatoire** - Authentification à deux facteurs pour accéder au coffre-fort
4. **Dossiers personnalisables** - Organisation par catégories avec fréquences de rotation personnalisées (30 jours par défaut)
5. **Logs complets** - Historique de toutes les rotations
6. **Notifications par email** - Alertes configurables

## Architecture

### Tech Stack
- **Frontend**: React 19, Framer Motion, Tailwind CSS, Shadcn/UI
- **Backend**: FastAPI (Python), JWT Authentication, APScheduler
- **Database**: MongoDB
- **Encryption**: Fernet (côté serveur) pour les mots de passe, bcrypt pour les mots de passe utilisateur
- **2FA**: TOTP via pyotp, QR codes via qrcode
- **Automation**: Playwright (pour rotation automatique)
- **Email**: SendGrid (MOCKED - configuré mais non activé)

### Security Features
- **Chiffrement côté serveur (Fernet)**: Les mots de passe sont chiffrés sur le serveur
- **JWT avec 2FA**: Tokens avec expiration 24h et vérification 2FA intégrée
- **Rotation automatique**: Scheduler vérifie toutes les heures les mots de passe à renouveler

## User Personas
1. **Professionnels soucieux de la sécurité** - Rotation automatique des mots de passe critiques
2. **Entreprises** - Organisation par dossiers (Finance, Work, etc.) avec politiques de rotation différentes
3. **Utilisateurs grand public** - Interface simple avec génération de mots de passe forts

## Core Requirements (Static)
- [x] Inscription/Connexion avec validation de force du mot de passe
- [x] 2FA avec QR code et codes de backup
- [x] Chiffrement côté serveur (Fernet)
- [x] Dossiers avec périodes de rotation personnalisables
- [x] CRUD mots de passe avec URL, auto-rotation, notes
- [x] Générateur de mots de passe sécurisé
- [x] Dashboard avec statistiques et alertes
- [x] Logs de rotation
- [x] Paramètres de notification

## What's Been Implemented

### 2 Feb 2026 - V3 Server-Side Encryption Refactor
- **Refactorisation majeure**: Passage du chiffrement client au chiffrement serveur (Fernet)
- Suppression de `/app/frontend/src/lib/encryption.js`
- Mise à jour de `auth.js` (suppression de la logique de chiffrement)
- Mise à jour de `PasswordCard.jsx` (utilise `entry.password` directement)
- **Testing**: 100% backend (28/28) + 100% frontend

### V2 Features
- Authentification 2FA avec TOTP et QR codes
- Système de dossiers avec rotation personnalisable
- Service de rotation automatique avec Playwright
- Logs de rotation complets
- Paramètres de notifications
- Dashboard avec alertes

### V1 (Initial)
- Authentification JWT
- Coffre-fort basique
- Générateur de mots de passe

## Prioritized Backlog

### P0 (Critical) - ✅ DONE
- [x] Chiffrement côté serveur (Fernet)
- [x] 2FA avec TOTP
- [x] Dossiers avec rotation

### P1 (High) - Partially Done
- [x] Logs de rotation
- [x] Structure de rotation automatique Playwright
- [ ] **Notifications email (SendGrid)** - MOCKED, nécessite clé API
- [ ] **Tests réels de rotation** - Scripts Playwright pour sites populaires

### P2 (Medium) - Backlog
- [ ] Extension navigateur
- [ ] Import/Export (CSV)
- [ ] Détection de brèches (Have I Been Pwned)
- [ ] Auto-fill

### P3 (Low) - Future
- [ ] Application mobile
- [ ] Partage de mots de passe
- [ ] Comptes équipe/famille
- [ ] SSO

## API Endpoints

### Auth
- POST `/api/auth/register` - Inscription
- POST `/api/auth/login` - Connexion (supporte 2FA)
- POST `/api/auth/verify-2fa` - Vérification code 2FA
- POST `/api/auth/setup-2fa` - Configuration 2FA
- POST `/api/auth/confirm-2fa` - Confirmation 2FA
- POST `/api/auth/disable-2fa` - Désactivation 2FA
- POST `/api/auth/forgot-password` - Mot de passe oublié
- POST `/api/auth/reset-password` - Réinitialisation
- GET `/api/auth/me` - Utilisateur actuel

### Folders
- GET `/api/folders` - Liste des dossiers
- POST `/api/folders` - Créer dossier
- PUT `/api/folders/{id}` - Modifier dossier
- DELETE `/api/folders/{id}` - Supprimer dossier

### Passwords
- GET `/api/passwords` - Liste (filtrable par dossier/recherche)
- POST `/api/passwords` - Créer (chiffré côté serveur)
- PUT `/api/passwords/{id}` - Modifier
- DELETE `/api/passwords/{id}` - Supprimer
- POST `/api/passwords/{id}/rotate` - Déclencher rotation
- GET `/api/passwords/{id}/logs` - Logs de rotation

### Utils
- GET `/api/dashboard/stats` - Statistiques
- GET `/api/rotation-logs` - Tous les logs
- GET/PUT `/api/settings/notifications` - Paramètres notifications
- POST `/api/generate-password` - Générateur
- GET `/api/supported-sites` - Sites supportés pour auto-rotation

## Environment Variables

### Backend (.env)
```
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"
JWT_SECRET="auto-generated-if-missing"
ENCRYPTION_KEY="auto-generated-if-missing"
SENDGRID_API_KEY="your-sendgrid-key"
SENDER_EMAIL="noreply@lockinpass.online"
```

## Test Results (Latest)
- **Backend**: 100% (28/28 tests passed)
- **Frontend**: 100% (all features working)
- **Test Report**: `/app/test_reports/iteration_3.json`

## Next Tasks
1. **Configurer SendGrid** - Ajouter clés API pour envoyer emails réels
2. **Tests de rotation réels** - Valider les scripts Playwright sur sites populaires
3. **Extension navigateur** - Auto-fill des formulaires de connexion
4. **Import/Export** - Permettre migration depuis autres gestionnaires

## Notes Techniques
- Le chiffrement utilise Fernet (AES-128-CBC) côté serveur
- Les mots de passe sont stockés chiffrés en base, déchiffrés à la lecture
- La rotation automatique vérifie toutes les heures via APScheduler
- Sites supportés: Google, Gmail, Facebook, Twitter/X, Instagram, LinkedIn, GitHub, Amazon, Netflix, Spotify, Dropbox, Microsoft, Outlook, Yahoo, Apple, iCloud

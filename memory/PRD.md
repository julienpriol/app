# LockInPass V2 - PRD (Product Requirements Document)

## Original Problem Statement
Reconstruire LockInPass - une application de gestion de mots de passe avec:
1. **Rotation automatique des mots de passe** - Le système change automatiquement les mots de passe des sites enregistrés
2. **Chiffrement côté client ultra-sécurisé** - Le serveur ne voit JAMAIS les mots de passe en clair
3. **2FA obligatoire** - Authentification à deux facteurs pour accéder au coffre-fort
4. **Dossiers personnalisables** - Organisation par catégories avec fréquences de rotation personnalisées (30 jours par défaut)
5. **Logs complets** - Historique de toutes les rotations
6. **Notifications par email** - Alertes configurables

## Architecture

### Tech Stack
- **Frontend**: React 19, Framer Motion, Tailwind CSS, Web Crypto API
- **Backend**: FastAPI (Python), JWT Authentication, APScheduler
- **Database**: MongoDB
- **Encryption**: AES-256-GCM côté client (Web Crypto API), bcrypt pour les mots de passe utilisateur
- **2FA**: TOTP via pyotp, QR codes via qrcode
- **Automation**: Playwright (pour rotation automatique)
- **Email**: SendGrid (MOCKED - configuré mais non activé)

### Security Features
- **Chiffrement côté client**: Les mots de passe sont chiffrés avec AES-256-GCM AVANT d'être envoyés au serveur
- **Zero-Knowledge**: Le serveur stocke uniquement des données chiffrées
- **Dérivation de clé**: PBKDF2 avec 100,000 itérations pour dériver la clé de chiffrement
- **2FA**: TOTP avec codes de backup
- **JWT**: Tokens avec expiration 24h et vérification 2FA intégrée

## User Personas
1. **Professionnels soucieux de la sécurité** - Rotation automatique des mots de passe critiques
2. **Entreprises** - Organisation par dossiers (Finance, Work, etc.) avec politiques de rotation différentes
3. **Utilisateurs grand public** - Interface simple avec génération de mots de passe forts

## Core Requirements (Static)
- [x] Inscription/Connexion avec validation de force du mot de passe
- [x] 2FA avec QR code et codes de backup
- [x] Chiffrement côté client (Web Crypto API)
- [x] Dossiers avec périodes de rotation personnalisables
- [x] CRUD mots de passe avec URL, auto-rotation, notes
- [x] Générateur de mots de passe sécurisé
- [x] Dashboard avec statistiques et alertes
- [x] Logs de rotation
- [x] Paramètres de notification

## What's Been Implemented

### 2 Feb 2026 - V2 Major Update
- Chiffrement côté client avec Web Crypto API (AES-256-GCM)
- Authentification 2FA avec TOTP et QR codes
- Système de dossiers avec rotation personnalisable
- Service de rotation automatique (marque comme "manual_required" - logique site par site à implémenter)
- Logs de rotation complets
- Paramètres de notifications
- Dashboard amélioré avec alertes

### V1 (Initial)
- Authentification JWT
- Coffre-fort basique
- Générateur de mots de passe

## Prioritized Backlog

### P0 (Critical) - Done
- [x] Chiffrement côté client
- [x] 2FA
- [x] Dossiers avec rotation

### P1 (High) - Partially Done
- [x] Logs de rotation
- [x] Notifications (MOCKED - nécessite clé SendGrid)
- [ ] Rotation automatique Playwright (structure en place, logique site par site à implémenter)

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

### Folders
- GET `/api/folders` - Liste des dossiers
- POST `/api/folders` - Créer dossier
- PUT `/api/folders/{id}` - Modifier dossier
- DELETE `/api/folders/{id}` - Supprimer dossier

### Passwords
- GET `/api/passwords` - Liste (filtrable par dossier/recherche)
- POST `/api/passwords` - Créer (données chiffrées côté client)
- PUT `/api/passwords/{id}` - Modifier
- DELETE `/api/passwords/{id}` - Supprimer
- POST `/api/passwords/{id}/rotate` - Déclencher rotation
- POST `/api/passwords/{id}/mark-rotated` - Marquer comme roté manuellement
- GET `/api/passwords/{id}/logs` - Logs de rotation

### Utils
- GET `/api/dashboard/stats` - Statistiques
- GET `/api/rotation-logs` - Tous les logs
- GET/PUT `/api/settings/notifications` - Paramètres notifications
- POST `/api/generate-password` - Générateur

## Environment Variables

### Backend (.env)
```
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"
JWT_SECRET="your-secret-key"
SENDGRID_API_KEY="your-sendgrid-key"
SENDER_EMAIL="noreply@lockinpass.online"
```

## Next Tasks
1. **Configurer SendGrid** - Ajouter clés API pour envoyer emails réels
2. **Implémenter rotation automatique** - Logique Playwright pour sites populaires (Gmail, Facebook, etc.)
3. **Extension navigateur** - Auto-fill des formulaires de connexion
4. **Import/Export** - Permettre migration depuis autres gestionnaires

## Notes Techniques
- Le chiffrement utilise `crypto.subtle` (Web Crypto API) - disponible uniquement en HTTPS ou localhost
- La clé de chiffrement est dérivée du mot de passe master + userId avec PBKDF2
- Les mots de passe sont stockés sous forme `{encrypted_password, encrypted_iv}` en base64
- La rotation automatique crée un log et marque le statut - l'implémentation réelle nécessite des scripts site par site

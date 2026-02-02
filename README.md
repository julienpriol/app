# 🔐 LockInPass - Gestionnaire de Mots de Passe avec Rotation Automatique

[![Version](https://img.shields.io/badge/version-3.0-blue.svg)](https://github.com)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-Production%20Ready-brightgreen.svg)](https://lockpass.online)

## 📋 Table des matières

- [Présentation](#-présentation)
- [Fonctionnalités](#-fonctionnalités)
- [Architecture](#-architecture)
- [Installation locale](#-installation-locale)
- [Configuration](#-configuration)
- [Déploiement](#-déploiement)
- [API Documentation](#-api-documentation)
- [Ce qui reste à faire](#-ce-qui-reste-à-faire)
- [Sécurité](#-sécurité)
- [Contribuer](#-contribuer)

---

## 🎯 Présentation

**LockInPass** est un gestionnaire de mots de passe moderne et sécurisé avec une fonctionnalité unique : **la rotation automatique des mots de passe**.

### Pourquoi LockInPass ?

Les gestionnaires de mots de passe traditionnels stockent vos mots de passe, mais vous devez toujours les changer manuellement. LockInPass va plus loin :

- 🔄 **Rotation automatique** : Change automatiquement vos mots de passe sur les sites supportés
- 🔒 **Chiffrement serveur** : Vos mots de passe sont chiffrés avec Fernet (AES-128)
- 🛡️ **2FA obligatoire** : Authentification à deux facteurs avec TOTP
- 📁 **Organisation** : Dossiers personnalisables avec périodes de rotation différentes
- 📊 **Dashboard** : Vue d'ensemble de votre sécurité

### Sites supportés pour la rotation automatique

- Google / Gmail
- GitHub
- Facebook
- Twitter / X
- LinkedIn
- Instagram
- Amazon
- Netflix
- Spotify
- Microsoft / Outlook
- Et plus...

---

## ✨ Fonctionnalités

### Core Features (Implémentées ✅)

| Fonctionnalité | Description | Status |
|----------------|-------------|--------|
| 🔐 Authentification | Register, Login, JWT, Forgot Password | ✅ |
| 🛡️ 2FA (TOTP) | QR Code + 10 codes de backup | ✅ |
| 🗝️ Coffre-fort | CRUD complet des mots de passe | ✅ |
| 🔒 Chiffrement | Fernet (AES-128) côté serveur | ✅ |
| 📁 Dossiers | Organisation avec rotation personnalisée | ✅ |
| 🎲 Générateur | Mots de passe sécurisés configurables | ✅ |
| 📊 Dashboard | Stats, score de sécurité, alertes | ✅ |
| 📜 Logs | Historique des rotations | ✅ |
| ⚙️ Paramètres | Notifications, profil, 2FA | ✅ |
| 🔄 Service Rotation | Playwright automation | ✅ |

### En cours / À faire 🚧

| Fonctionnalité | Description | Priorité |
|----------------|-------------|----------|
| 📧 Emails | SendGrid (actuellement MOCKÉ) | P0 |
| 🧪 Tests rotation réels | Valider sur vrais comptes | P1 |
| 🔌 Extension navigateur | Autofill | P2 |
| 📥 Import/Export | CSV, autres gestionnaires | P2 |
| 🔍 Have I Been Pwned | Détection de brèches | P3 |
| 📱 App mobile | iOS/Android | P3 |

---

## 🏗️ Architecture

```
lockpass/
├── backend/                    # API FastAPI (Python)
│   ├── server.py              # Point d'entrée principal
│   ├── rotation_service_v2.py # Service de rotation Playwright
│   ├── requirements.txt       # Dépendances Python
│   └── .env                   # Variables d'environnement
│
├── frontend/                   # Application React
│   ├── src/
│   │   ├── pages/             # Pages de l'application
│   │   │   ├── DashboardPage.jsx
│   │   │   ├── VaultPage.jsx
│   │   │   ├── FoldersPage.jsx
│   │   │   ├── GeneratorPage.jsx
│   │   │   ├── RotationLogsPage.jsx
│   │   │   └── SettingsPage.jsx
│   │   ├── components/        # Composants réutilisables
│   │   │   ├── Sidebar.jsx
│   │   │   ├── PasswordCard.jsx
│   │   │   ├── PasswordModal.jsx
│   │   │   └── ui/            # Shadcn/UI components
│   │   └── lib/
│   │       ├── api.js         # Client API
│   │       └── auth.js        # Context d'authentification
│   ├── package.json
│   └── .env
│
├── memory/
│   └── PRD.md                 # Product Requirements Document
│
└── README.md
```

### Stack Technique

| Couche | Technologies |
|--------|--------------|
| **Frontend** | React 19, TailwindCSS, Framer Motion, Shadcn/UI |
| **Backend** | FastAPI, Pydantic, Motor (async MongoDB) |
| **Database** | MongoDB |
| **Auth** | JWT + TOTP (pyotp) |
| **Encryption** | Fernet (cryptography) |
| **Automation** | Playwright |
| **Scheduler** | APScheduler |

---

## 🚀 Installation locale

### Prérequis

- **Python** 3.11+
- **Node.js** 18+
- **MongoDB** 6.0+
- **Yarn** (recommandé) ou npm

### 1. Cloner le repository

```bash
git clone https://github.com/votre-username/lockpass.git
cd lockpass
```

### 2. Backend Setup

```bash
cd backend

# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou: venv\Scripts\activate  # Windows

# Installer les dépendances
pip install -r requirements.txt

# Installer Playwright (pour la rotation automatique)
playwright install chromium

# Configurer les variables d'environnement
cp .env.example .env
# Éditer .env avec vos valeurs
```

### 3. Frontend Setup

```bash
cd frontend

# Installer les dépendances
yarn install
# ou: npm install

# Configurer les variables d'environnement
cp .env.example .env
# Éditer .env avec vos valeurs
```

### 4. Démarrer MongoDB

```bash
# Avec Docker
docker run -d -p 27017:27017 --name mongodb mongo:6

# Ou installation locale
mongod --dbpath /data/db
```

### 5. Lancer l'application

```bash
# Terminal 1 - Backend
cd backend
source venv/bin/activate
uvicorn server:app --host 0.0.0.0 --port 8001 --reload

# Terminal 2 - Frontend
cd frontend
yarn start
```

L'application sera accessible sur :
- **Frontend** : http://localhost:3000
- **Backend API** : http://localhost:8001
- **API Docs** : http://localhost:8001/docs

---

## ⚙️ Configuration

### Variables d'environnement Backend (`backend/.env`)

```env
# Base de données
MONGO_URL=mongodb://localhost:27017
DB_NAME=lockpass_db

# Sécurité (générés automatiquement si absents)
JWT_SECRET=your-super-secret-jwt-key-min-32-chars
ENCRYPTION_KEY=your-fernet-encryption-key

# CORS
CORS_ORIGINS=http://localhost:3000,https://lockpass.online

# Email (optionnel)
SENDGRID_API_KEY=your-sendgrid-api-key
SENDER_EMAIL=noreply@lockpass.online

# Playwright
PLAYWRIGHT_BROWSERS_PATH=/path/to/browsers
```

### Variables d'environnement Frontend (`frontend/.env`)

```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

### Génération des clés de sécurité

```python
# Générer JWT_SECRET
import secrets
print(secrets.token_hex(32))

# Générer ENCRYPTION_KEY (Fernet)
from cryptography.fernet import Fernet
print(Fernet.generate_key().decode())
```

---

## 🌐 Déploiement

### Option 1 : Déploiement via Emergent (Recommandé)

1. Créer un compte sur [Emergent](https://app.emergent.sh)
2. Importer le repository
3. Cliquer sur **Deploy**
4. Configurer le domaine personnalisé (ex: lockpass.online)

### Option 2 : Déploiement Docker

```dockerfile
# Dockerfile (à créer)
FROM python:3.11-slim

WORKDIR /app

# Backend
COPY backend/requirements.txt .
RUN pip install -r requirements.txt
RUN playwright install chromium --with-deps

COPY backend/ ./backend/

# Frontend build
FROM node:18 AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/yarn.lock ./
RUN yarn install
COPY frontend/ ./
RUN yarn build

# Final image
FROM python:3.11-slim
COPY --from=0 /app /app
COPY --from=frontend-build /app/frontend/build /app/frontend/build

CMD ["uvicorn", "backend.server:app", "--host", "0.0.0.0", "--port", "8001"]
```

```bash
# Build et run
docker build -t lockpass .
docker run -d -p 8001:8001 \
  -e MONGO_URL=mongodb://host.docker.internal:27017 \
  -e DB_NAME=lockpass_db \
  lockpass
```

### Option 3 : Déploiement VPS (DigitalOcean, OVH, etc.)

```bash
# 1. Se connecter au serveur
ssh root@your-server-ip

# 2. Installer les dépendances
apt update && apt install -y python3 python3-pip nodejs npm mongodb nginx

# 3. Cloner le repo
git clone https://github.com/votre-username/lockpass.git
cd lockpass

# 4. Setup backend
cd backend
pip3 install -r requirements.txt
playwright install chromium --with-deps

# 5. Setup frontend
cd ../frontend
npm install
npm run build

# 6. Configurer Nginx
cat > /etc/nginx/sites-available/lockpass << 'EOF'
server {
    listen 80;
    server_name lockpass.online;

    location / {
        root /path/to/lockpass/frontend/build;
        try_files $uri /index.html;
    }

    location /api {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
    }
}
EOF

ln -s /etc/nginx/sites-available/lockpass /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx

# 7. Configurer systemd pour le backend
cat > /etc/systemd/system/lockpass.service << 'EOF'
[Unit]
Description=LockInPass Backend
After=network.target mongodb.service

[Service]
Type=simple
User=root
WorkingDirectory=/path/to/lockpass/backend
Environment="MONGO_URL=mongodb://localhost:27017"
Environment="DB_NAME=lockpass_db"
ExecStart=/usr/bin/python3 -m uvicorn server:app --host 0.0.0.0 --port 8001
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl enable lockpass
systemctl start lockpass

# 8. SSL avec Let's Encrypt
apt install certbot python3-certbot-nginx
certbot --nginx -d lockpass.online
```

---

## 📚 API Documentation

### Authentification

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/api/auth/register` | Inscription |
| POST | `/api/auth/login` | Connexion |
| POST | `/api/auth/verify-2fa` | Vérifier code 2FA |
| POST | `/api/auth/setup-2fa` | Configurer 2FA |
| POST | `/api/auth/confirm-2fa` | Confirmer 2FA |
| POST | `/api/auth/disable-2fa` | Désactiver 2FA |
| POST | `/api/auth/forgot-password` | Mot de passe oublié |
| POST | `/api/auth/reset-password` | Réinitialiser |
| GET | `/api/auth/me` | Utilisateur actuel |

### Mots de passe

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/passwords` | Liste (filtrable) |
| POST | `/api/passwords` | Créer |
| GET | `/api/passwords/{id}` | Détails |
| PUT | `/api/passwords/{id}` | Modifier |
| DELETE | `/api/passwords/{id}` | Supprimer |
| POST | `/api/passwords/{id}/rotate` | Rotation manuelle |
| GET | `/api/passwords/{id}/logs` | Logs de rotation |

### Dossiers

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/folders` | Liste |
| POST | `/api/folders` | Créer |
| PUT | `/api/folders/{id}` | Modifier |
| DELETE | `/api/folders/{id}` | Supprimer |

### Utilitaires

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| GET | `/api/dashboard/stats` | Statistiques |
| POST | `/api/generate-password` | Générer mot de passe |
| GET | `/api/supported-sites` | Sites supportés |
| GET | `/api/rotation-logs` | Tous les logs |
| GET/PUT | `/api/settings/notifications` | Paramètres notifications |
| POST | `/api/rotation/test` | Tester rotation |

### Exemple d'utilisation

```bash
# 1. Inscription
curl -X POST http://localhost:8001/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"SecurePass123!","name":"John"}'

# 2. Connexion
TOKEN=$(curl -s -X POST http://localhost:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"SecurePass123!"}' | jq -r '.access_token')

# 3. Ajouter un mot de passe
curl -X POST http://localhost:8001/api/passwords \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"title":"GitHub","url":"https://github.com","username":"myuser","password":"mypassword","auto_rotate":true}'

# 4. Lister les mots de passe
curl http://localhost:8001/api/passwords \
  -H "Authorization: Bearer $TOKEN"
```

---

## 📝 Ce qui reste à faire

### Priorité 0 (Critique)

- [ ] **Configurer SendGrid** pour les emails réels
  - Actuellement les notifications sont stockées en DB mais pas envoyées
  - Nécessite une clé API SendGrid

### Priorité 1 (Important)

- [ ] **Tester la rotation sur de vrais comptes**
  - Les scripts Playwright sont implémentés mais pas testés en conditions réelles
  - Nécessite des comptes de test sur chaque plateforme (sans 2FA)

- [ ] **Ajouter plus de sites supportés**
  - Banques, services cloud, etc.
  - Chaque site nécessite un script Playwright spécifique

### Priorité 2 (Amélioration)

- [ ] **Extension navigateur**
  - Autofill des formulaires de connexion
  - Chrome + Firefox

- [ ] **Import/Export**
  - Import CSV depuis LastPass, 1Password, Bitwarden
  - Export du coffre-fort

- [ ] **Amélioration UI**
  - Mode clair/sombre
  - Plus d'animations
  - Responsive mobile amélioré

### Priorité 3 (Future)

- [ ] **Intégration Have I Been Pwned**
  - Vérifier si les mots de passe ont fuité

- [ ] **Application mobile**
  - React Native ou Flutter
  - iOS + Android

- [ ] **Partage de mots de passe**
  - Partager avec d'autres utilisateurs
  - Comptes équipe/famille

- [ ] **Audit de sécurité**
  - Pentest professionnel
  - Certification SOC 2

---

## 🔒 Sécurité

### Mesures implémentées

| Mesure | Description |
|--------|-------------|
| **Chiffrement Fernet** | AES-128-CBC pour les mots de passe |
| **Hachage bcrypt** | Pour les mots de passe utilisateur |
| **JWT avec expiration** | Tokens 24h |
| **2FA TOTP** | Compatible Google Authenticator |
| **Codes de backup** | 10 codes à usage unique |
| **CORS configuré** | Domaines autorisés uniquement |
| **Rate limiting** | Protection contre le brute force |

### Recommandations de production

1. **HTTPS obligatoire** - Toujours utiliser SSL/TLS
2. **Variables d'environnement** - Ne jamais commiter les secrets
3. **Backup MongoDB** - Sauvegardes régulières chiffrées
4. **Monitoring** - Alertes sur les tentatives de connexion échouées
5. **Audit logs** - Tracer toutes les actions sensibles

### Signaler une vulnérabilité

Si vous découvrez une faille de sécurité, contactez-nous à : security@lockpass.online

---

## 🤝 Contribuer

Les contributions sont les bienvenues !

1. Fork le projet
2. Créer une branche (`git checkout -b feature/AmazingFeature`)
3. Commit (`git commit -m 'Add AmazingFeature'`)
4. Push (`git push origin feature/AmazingFeature`)
5. Ouvrir une Pull Request

### Guidelines

- Suivre le style de code existant
- Ajouter des tests pour les nouvelles fonctionnalités
- Mettre à jour la documentation
- Écrire des messages de commit clairs

---

## 📄 License

MIT License - voir [LICENSE](LICENSE) pour plus de détails.

---

## 📞 Contact

- **Website** : [lockpass.online](https://lockpass.online)
- **Email** : contact@lockpass.online
- **GitHub Issues** : Pour les bugs et suggestions

---

<p align="center">
  Made with ❤️ by LockInPass Team
</p>

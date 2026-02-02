# 🚀 Guide de Déploiement Local → lockpass.online

Ce tutoriel vous explique comment modifier votre application LockInPass depuis Visual Studio Code et déployer les modifications sur votre domaine **lockpass.online**.

---

## 📋 Table des matières

1. [Prérequis](#1--prérequis)
2. [Configuration initiale (une seule fois)](#2--configuration-initiale-une-seule-fois)
3. [Workflow quotidien de développement](#3--workflow-quotidien-de-développement)
4. [Déployer sur lockpass.online](#4--déployer-sur-lockpassonline)
5. [Résolution de problèmes](#5--résolution-de-problèmes)

---

## 1. 📦 Prérequis

### Logiciels à installer

| Logiciel | Version | Lien de téléchargement |
|----------|---------|------------------------|
| **Visual Studio Code** | Latest | [code.visualstudio.com](https://code.visualstudio.com/) |
| **Node.js** | 18+ | [nodejs.org](https://nodejs.org/) |
| **Python** | 3.11+ | [python.org](https://www.python.org/downloads/) |
| **MongoDB** | 6.0+ | [mongodb.com](https://www.mongodb.com/try/download/community) |
| **Git** | Latest | [git-scm.com](https://git-scm.com/downloads) |
| **Yarn** | Latest | `npm install -g yarn` |

### Extensions VS Code recommandées

Ouvrez VS Code et installez ces extensions (Ctrl+Shift+X) :

- **Python** (Microsoft)
- **Pylance** (Microsoft)
- **ES7+ React/Redux/React-Native snippets**
- **Tailwind CSS IntelliSense**
- **GitLens**
- **Thunder Client** (pour tester les APIs)

---

## 2. 🔧 Configuration initiale (une seule fois)

### Étape 1 : Récupérer le code depuis Emergent

```bash
# 1. Créer un dossier pour le projet
mkdir ~/Projects
cd ~/Projects

# 2. Cloner depuis GitHub (si connecté à Emergent via GitHub)
git clone https://github.com/VOTRE-USERNAME/lockpass.git
cd lockpass

# OU télécharger le ZIP depuis Emergent :
# - Aller sur app.emergent.sh
# - Ouvrir votre projet LockInPass
# - Cliquer sur "Download Code" ou "Save to GitHub"
```

### Étape 2 : Configurer le Backend

```bash
# 1. Aller dans le dossier backend
cd backend

# 2. Créer un environnement virtuel Python
python -m venv venv

# 3. Activer l'environnement virtuel
# Sur Windows :
venv\Scripts\activate
# Sur Mac/Linux :
source venv/bin/activate

# 4. Installer les dépendances
pip install -r requirements.txt

# 5. Installer Playwright pour la rotation automatique
playwright install chromium

# 6. Créer le fichier .env
cp .env.example .env
```

### Étape 3 : Configurer le fichier `backend/.env`

Ouvrez `backend/.env` dans VS Code et configurez :

```env
# Base de données locale
MONGO_URL=mongodb://localhost:27017
DB_NAME=lockpass_local

# Sécurité - Générez vos propres clés !
JWT_SECRET=votre-cle-jwt-super-secrete-32-caracteres-minimum
ENCRYPTION_KEY=votre-cle-fernet-generee

# CORS - Autoriser le frontend local
CORS_ORIGINS=http://localhost:3000

# Email (optionnel pour le dev local)
# SENDGRID_API_KEY=votre-cle-sendgrid
# SENDER_EMAIL=noreply@lockpass.online
```

> 💡 **Générer les clés de sécurité** :
> ```python
> # Dans un terminal Python
> import secrets
> print("JWT_SECRET:", secrets.token_hex(32))
> 
> from cryptography.fernet import Fernet
> print("ENCRYPTION_KEY:", Fernet.generate_key().decode())
> ```

### Étape 4 : Configurer le Frontend

```bash
# 1. Aller dans le dossier frontend
cd ../frontend

# 2. Installer les dépendances
yarn install

# 3. Créer le fichier .env
cp .env.example .env
```

### Étape 5 : Configurer le fichier `frontend/.env`

```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

### Étape 6 : Démarrer MongoDB

```bash
# Option 1 : Avec Docker (recommandé)
docker run -d -p 27017:27017 --name mongodb-lockpass mongo:6

# Option 2 : Installation locale
# Suivre les instructions sur mongodb.com
mongod --dbpath /data/db
```

### Étape 7 : Ouvrir le projet dans VS Code

```bash
# Depuis le dossier racine du projet
code .
```

---

## 3. 💻 Workflow quotidien de développement

### Démarrer l'environnement de développement

Ouvrez **3 terminaux** dans VS Code (Ctrl+Shift+`) :

#### Terminal 1 : MongoDB (si pas Docker)
```bash
mongod --dbpath /data/db
```

#### Terminal 2 : Backend
```bash
cd backend
source venv/bin/activate  # ou venv\Scripts\activate sur Windows
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

#### Terminal 3 : Frontend
```bash
cd frontend
yarn start
```

### Accéder à l'application

| Service | URL |
|---------|-----|
| **Frontend** | http://localhost:3000 |
| **Backend API** | http://localhost:8001 |
| **API Docs (Swagger)** | http://localhost:8001/docs |

### Faire des modifications

1. **Modifier le code** dans VS Code
2. **Le hot-reload** applique automatiquement les changements
3. **Tester** dans le navigateur

### Commandes utiles

```bash
# Vérifier les erreurs de linting (frontend)
cd frontend && yarn lint

# Vérifier les erreurs Python (backend)
cd backend && python -m py_compile server.py

# Lancer les tests backend
cd backend && pytest

# Build du frontend (pour vérifier avant déploiement)
cd frontend && yarn build
```

---

## 4. 🌐 Déployer sur lockpass.online

### Méthode 1 : Via GitHub (Recommandée)

Cette méthode utilise GitHub comme intermédiaire entre votre code local et Emergent.

#### Étape 1 : Connecter Emergent à GitHub (une seule fois)

1. Aller sur **[app.emergent.sh](https://app.emergent.sh)**
2. Ouvrir votre projet LockInPass
3. Cliquer sur **"Save to GitHub"**
4. Autoriser Emergent à accéder à votre GitHub
5. Créer ou sélectionner un repository

#### Étape 2 : Configurer Git en local

```bash
# 1. Vérifier que vous êtes dans le bon dossier
cd ~/Projects/lockpass

# 2. Configurer votre identité Git (si pas déjà fait)
git config --global user.name "Votre Nom"
git config --global user.email "votre@email.com"

# 3. Vérifier le remote
git remote -v
# Devrait afficher : origin https://github.com/VOTRE-USERNAME/lockpass.git

# Si le remote n'existe pas, l'ajouter :
git remote add origin https://github.com/VOTRE-USERNAME/lockpass.git
```

#### Étape 3 : Pousser vos modifications

```bash
# 1. Voir les fichiers modifiés
git status

# 2. Ajouter les modifications
git add .

# 3. Créer un commit
git commit -m "Description de vos modifications"

# 4. Pousser vers GitHub
git push origin main
```

#### Étape 4 : Déployer depuis Emergent

1. Aller sur **[app.emergent.sh](https://app.emergent.sh)**
2. Ouvrir votre projet LockInPass
3. Cliquer sur **"Pull from GitHub"** pour synchroniser
4. Cliquer sur **"Deploy"**
5. Sélectionner **"Update existing deployment"** (lockpass.online)
6. Attendre ~10-15 minutes

#### Étape 5 : Vérifier le déploiement

Ouvrir https://lockpass.online et vérifier que vos modifications sont visibles.

---

### Méthode 2 : Upload direct sur Emergent

Si vous ne voulez pas utiliser GitHub :

1. **Créer un ZIP** de votre projet (sans `node_modules` et `venv`)
2. Aller sur **app.emergent.sh**
3. Cliquer sur **"Upload Code"**
4. Sélectionner votre ZIP
5. Cliquer sur **"Deploy"**

---

### Méthode 3 : Développer directement sur Emergent

Vous pouvez aussi modifier le code directement dans l'éditeur Emergent :

1. Aller sur **app.emergent.sh**
2. Ouvrir votre projet
3. Utiliser l'éditeur de code intégré
4. Les modifications sont automatiquement en preview
5. Cliquer sur **"Deploy"** quand vous êtes satisfait

---

## 5. 🔧 Résolution de problèmes

### Problème : "Module not found" lors du build

```bash
# Frontend
cd frontend
rm -rf node_modules
yarn install

# Backend
cd backend
pip install -r requirements.txt
```

### Problème : MongoDB ne démarre pas

```bash
# Vérifier si MongoDB est déjà en cours d'exécution
# Windows
tasklist | findstr mongod

# Mac/Linux
ps aux | grep mongod

# Tuer le processus et redémarrer
# Windows
taskkill /F /IM mongod.exe

# Mac/Linux
killall mongod
```

### Problème : Port 3000 ou 8001 déjà utilisé

```bash
# Trouver le processus qui utilise le port
# Windows
netstat -ano | findstr :3000

# Mac/Linux
lsof -i :3000

# Tuer le processus (remplacer PID par le numéro trouvé)
# Windows
taskkill /F /PID <PID>

# Mac/Linux
kill -9 <PID>
```

### Problème : Erreur CORS en développement

Vérifier que `backend/.env` contient :
```env
CORS_ORIGINS=http://localhost:3000
```

Et redémarrer le backend.

### Problème : Les modifications ne s'affichent pas sur lockpass.online

1. Vérifier que vous avez bien **push** sur GitHub
2. Vérifier que vous avez fait **"Pull from GitHub"** sur Emergent
3. Vérifier que le **Deploy** est terminé (pas de loading)
4. Vider le cache du navigateur (Ctrl+Shift+R)

### Problème : Erreur "Unauthorized" après déploiement

Les tokens JWT de développement ne sont pas valides en production. 
- Se déconnecter
- Se reconnecter sur lockpass.online

---

## 📝 Checklist avant déploiement

- [ ] Tester toutes les modifications en local
- [ ] Vérifier qu'il n'y a pas d'erreurs dans la console
- [ ] Faire un `yarn build` pour vérifier le build frontend
- [ ] Commit avec un message clair
- [ ] Push sur GitHub
- [ ] Pull sur Emergent
- [ ] Deploy et attendre la fin
- [ ] Tester sur lockpass.online

---

## 🎯 Raccourcis VS Code utiles

| Action | Raccourci |
|--------|-----------|
| Ouvrir un terminal | `Ctrl+Shift+` ` |
| Rechercher dans les fichiers | `Ctrl+Shift+F` |
| Aller à un fichier | `Ctrl+P` |
| Ouvrir la palette de commandes | `Ctrl+Shift+P` |
| Formater le document | `Shift+Alt+F` |
| Commenter/Décommenter | `Ctrl+/` |
| Multi-curseur | `Alt+Click` |
| Renommer un symbole | `F2` |

---

## 📚 Ressources supplémentaires

- [Documentation FastAPI](https://fastapi.tiangolo.com/)
- [Documentation React](https://react.dev/)
- [Documentation TailwindCSS](https://tailwindcss.com/docs)
- [Documentation MongoDB](https://www.mongodb.com/docs/)
- [Documentation Emergent](https://docs.emergent.sh/)

---

<p align="center">
  <strong>Bon développement ! 🚀</strong>
</p>

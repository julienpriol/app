# 🚀 Déploiement Local → OVH Cloud (lockpass.online)

Ce guide vous permet de déployer LockInPass depuis votre PC local vers votre serveur OVH **SANS passer par Emergent**.

---

## 📋 Prérequis

### Sur votre PC local :
- Git
- Node.js 18+
- Yarn
- SSH (intégré sur Mac/Linux, ou Git Bash sur Windows)

### Sur votre serveur OVH :
- Ubuntu 22.04 ou Debian 11
- Docker + Docker Compose (recommandé)

---

## 🔄 Méthode 0 : Déploiement Automatique (RECOMMANDÉ)

### Déployer automatiquement à chaque `git push origin main`

#### Étape 1 : Configurer les secrets GitHub

Voir le guide complet : [GITHUB_SECRETS_SETUP.md](./GITHUB_SECRETS_SETUP.md)

En résumé :
1. Générer une paire SSH
2. Ajouter la clé publique sur le serveur OVH
3. Ajouter 5 secrets dans GitHub (OVH_HOST, OVH_USER, OVH_SSH_KEY, etc.)

#### Étape 2 : Configuration initiale du serveur OVH

```bash
# Sur votre serveur OVH
ssh root@VOTRE_IP_OVH "bash -s" < setup-server.sh

# OU exécuter manuellement
ssh root@VOTRE_IP_OVH

# Puis sur le serveur :
apt update
curl -fsSL https://get.docker.com | sh
apt install -y docker-compose-plugin certbot
mkdir -p /var/www/lockpass
cd /var/www/lockpass

# Cloner le repo
git clone https://github.com/VOTRE-USERNAME/lockpass.git .

# Configurer SSL (Let's Encrypt)
certbot certonly --standalone -d lockpass.online -d www.lockpass.online
mkdir -p /var/www/lockpass/nginx/ssl
cp /etc/letsencrypt/live/lockpass.online/fullchain.pem /var/www/lockpass/nginx/ssl/
cp /etc/letsencrypt/live/lockpass.online/privkey.pem /var/www/lockpass/nginx/ssl/

# Créer .env en prod
cp deployment/.env.production.example .env
# Éditer .env et remplir les secrets (JWT_SECRET, ENCRYPTION_KEY, etc.)

# Lancer l'app
docker compose -f deployment/docker-compose.yml up -d --build
```

#### Étape 3 : Déployer automatiquement

```bash
# Depuis votre PC, avec vos modifications
git add .
git commit -m "Vos changements"
git push origin main
# ✅ GitHub Actions déclenche automatiquement le déploiement !
```

#### Voir les logs du déploiement

- **GitHub Actions logs** : https://github.com/VOTRE-USERNAME/lockpass/actions
- **Serveur OVH logs** : 
  ```bash
  ssh root@VOTRE_IP_OVH
  cd /var/www/lockpass
  docker compose logs -f backend
  docker compose logs -f frontend
  docker compose logs -f mongodb
  ```

---

## 👀 Où voir les mises à jour ?

### 1️⃣ Voir le déploiement en cours (GitHub Actions)

Après `git push origin main` :

1. Aller sur : https://github.com/VOTRE-USERNAME/lockpass/actions
2. Voir le dernier workflow "**Deploy to OVH**"
3. Cliquer dessus pour voir les détails
4. Les étapes :
   - ✅ **Checkout repository** : récupère votre code
   - ✅ **Deploy to OVH via SSH** : connecte au serveur et exécute les commandes

**Durée** : 2-5 min selon la taille des images Docker

### 2️⃣ Voir les logs sur le serveur OVH

Une fois le déploiement lancé, connectez-vous au serveur :

```bash
# Connexion SSH
ssh root@VOTRE_IP_OVH

# Aller dans le dossier de l'app
cd /var/www/lockpass

# Voir les logs EN DIRECT
docker compose logs -f

# Ou logs spécifiques
docker compose logs -f backend      # Logs FastAPI
docker compose logs -f frontend     # Logs Nginx
docker compose logs -f mongodb      # Logs base de données
```

**Exemples de logs utiles** :

```bash
# Backend a démarré
backend-1  | INFO:     Uvicorn running on http://0.0.0.0:8001

# Frontend Nginx prêt
frontend-1 | /docker-entrypoint.sh: Configuration complete; ready for start up

# Base de données OK
mongodb-1  | # [conn1] command admin.$cmd appName: "MongoDB Shell"
```

### 3️⃣ Voir l'état des services en temps réel

```bash
# Voir si les services tournent
docker compose ps

# Exemples de sortie :
# NAME                  COMMAND                  SERVICE      STATUS
# lockpass-backend      "uvicorn server:app"     backend      Up 2 minutes
# lockpass-frontend     "nginx -g daemon off"    frontend     Up 2 minutes
# lockpass-mongodb      "mongod --replSet rs0"   mongodb      Up 2 minutes
```

### 4️⃣ Tester l'application après déploiement

```bash
# Test du backend (API)
curl https://lockpass.online/api/health

# Devrait répondre 200 OK

# Vérifier les certificats SSL
curl -vI https://lockpass.online/
```

### 5️⃣ Logs d'erreur & troubleshooting

```bash
# Voir UNIQUEMENT les erreurs des 50 dernières lignes
docker compose logs --tail=50 | grep -i error

# Voir les logs d'un service avec timestamps
docker compose logs -f --timestamps backend

# Exporter les logs dans un fichier
docker compose logs > /tmp/lockpass_logs.txt
```

### 6️⃣ Tableau de bord - Résumé des commandes utiles

| Action | Commande |
|--------|----------|
| **Voir tous les logs** | `docker compose logs -f` |
| **Logs backend seulement** | `docker compose logs -f backend` |
| **Logs depuis 30 min** | `docker compose logs --since=30m` |
| **État des services** | `docker compose ps` |
| **Redémarrer tout** | `docker compose restart` |
| **Arrêter tout** | `docker compose down` |
| **Reconstruire les images** | `docker compose up -d --build` |
| **Nettoyer les vieux conteneurs** | `docker system prune -f` |

---

## 🐳 Méthode 1 : Déploiement Docker (Recommandé)

### Étape 1 : Première configuration du serveur OVH

```bash
# Connectez-vous à votre serveur OVH
ssh root@VOTRE_IP_OVH

# Installer Docker
curl -fsSL https://get.docker.com | sh
systemctl enable docker
systemctl start docker

# Installer Docker Compose
apt install docker-compose-plugin

# Créer le dossier de l'application
mkdir -p /var/www/lockpass
cd /var/www/lockpass

# Cloner votre code (depuis GitHub)
git clone https://github.com/VOTRE-USERNAME/lockpass.git .

# OU copier depuis votre PC (voir Méthode 2)
```

### Étape 2 : Configurer les variables d'environnement

```bash
# Créer le fichier .env pour Docker
cat > .env << 'EOF'
# Générez ces clés avec Python:
# python3 -c "import secrets; print(secrets.token_hex(32))"
# python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

JWT_SECRET=votre-cle-jwt-32-caracteres-minimum
ENCRYPTION_KEY=votre-cle-fernet
SENDGRID_API_KEY=votre-cle-sendgrid
SENDER_EMAIL=noreply@lockpass.online
EOF
```

### Étape 3 : Configurer SSL (Let's Encrypt)

```bash
# Installer Certbot
apt install certbot

# Obtenir les certificats SSL
certbot certonly --standalone -d lockpass.online -d www.lockpass.online

# Copier les certificats pour Docker
mkdir -p /var/www/lockpass/nginx/ssl
cp /etc/letsencrypt/live/lockpass.online/fullchain.pem /var/www/lockpass/nginx/ssl/
cp /etc/letsencrypt/live/lockpass.online/privkey.pem /var/www/lockpass/nginx/ssl/

# Configurer le renouvellement automatique
echo "0 3 * * * root certbot renew --quiet && cp /etc/letsencrypt/live/lockpass.online/*.pem /var/www/lockpass/nginx/ssl/ && docker restart lockpass-frontend" >> /etc/crontab
```

### Étape 4 : Lancer l'application

```bash
cd /var/www/lockpass

# Construire et démarrer
docker compose up -d --build

# Vérifier que tout fonctionne
docker compose ps
docker compose logs -f
```

### Étape 5 : Redéployer après modifications

**Depuis votre PC local :**

```bash
# 1. Faire vos modifications dans VS Code

# 2. Commit et push sur GitHub
git add .
git commit -m "Mes modifications"
git push origin main

# 3. Sur le serveur OVH (via SSH)
ssh root@VOTRE_IP_OVH
cd /var/www/lockpass
git pull origin main
docker compose up -d --build
```

**OU avec le script automatique (voir ci-dessous)**

---

## 📜 Méthode 2 : Script de déploiement automatique

### Configurer le script `deploy.sh`

1. Ouvrez `deploy.sh` dans VS Code
2. Modifiez ces variables :

```bash
SERVER_USER="root"                    # Votre user SSH
SERVER_IP="123.456.789.000"           # IP de votre serveur OVH
SERVER_PATH="/var/www/lockpass"       # Chemin sur le serveur
SSH_KEY="~/.ssh/id_rsa"               # Votre clé SSH
DOMAIN="lockpass.online"              # Votre domaine
```

### Exécuter le déploiement

```bash
# Depuis votre PC local, dans le dossier du projet
chmod +x deploy.sh
./deploy.sh
```

Le script va automatiquement :
1. ✅ Build le frontend
2. ✅ Copier les fichiers sur le serveur (rsync)
3. ✅ Installer les dépendances
4. ✅ Redémarrer les services
5. ✅ Vérifier que tout fonctionne

---

## 🖥️ Méthode 3 : Déploiement manuel (sans Docker)

### Sur le serveur OVH :

```bash
# 1. Installer les dépendances système
apt update
apt install -y python3 python3-pip python3-venv nodejs npm nginx mongodb-org

# 2. Démarrer MongoDB
systemctl enable mongod
systemctl start mongod

# 3. Configurer le backend
cd /var/www/lockpass/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium --with-deps

# 4. Créer le fichier .env du backend
cat > .env << 'EOF'
MONGO_URL=mongodb://localhost:27017
DB_NAME=lockpass_db
JWT_SECRET=votre-cle-jwt
ENCRYPTION_KEY=votre-cle-fernet
CORS_ORIGINS=https://lockpass.online
EOF

# 5. Configurer systemd pour le backend
cat > /etc/systemd/system/lockpass.service << 'EOF'
[Unit]
Description=LockInPass Backend
After=network.target mongod.service

[Service]
Type=simple
User=root
WorkingDirectory=/var/www/lockpass/backend
Environment="PATH=/var/www/lockpass/backend/venv/bin"
ExecStart=/var/www/lockpass/backend/venv/bin/uvicorn server:app --host 0.0.0.0 --port 8001
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable lockpass
systemctl start lockpass

# 6. Build du frontend (sur votre PC local, puis copier)
cd /var/www/lockpass/frontend
# Le dossier build/ doit être copié depuis votre PC

# 7. Configurer Nginx
cat > /etc/nginx/sites-available/lockpass << 'EOF'
server {
    listen 80;
    server_name lockpass.online www.lockpass.online;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name lockpass.online www.lockpass.online;

    ssl_certificate /etc/letsencrypt/live/lockpass.online/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/lockpass.online/privkey.pem;

    location / {
        root /var/www/lockpass/frontend/build;
        try_files $uri /index.html;
    }

    location /api {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
EOF

ln -sf /etc/nginx/sites-available/lockpass /etc/nginx/sites-enabled/
nginx -t
systemctl reload nginx
```

---

## 🔄 Commandes de maintenance

### Vérifier les logs

```bash
# Docker
docker compose logs -f backend
docker compose logs -f frontend

# Systemd
journalctl -u lockpass -f
tail -f /var/log/nginx/error.log
```

### Redémarrer les services

```bash
# Docker
docker compose restart

# Systemd
systemctl restart lockpass
systemctl restart nginx
```

### Mettre à jour l'application

```bash
# Avec Git
cd /var/www/lockpass
git pull origin main
docker compose up -d --build  # Docker
# OU
systemctl restart lockpass    # Systemd
```

### Backup de la base de données

```bash
# Docker
docker exec lockpass-mongodb mongodump --out /backup

# Local MongoDB
mongodump --out /backup/$(date +%Y%m%d)
```

---

## ❓ Troubleshooting

### L'API ne répond pas

```bash
# Vérifier que le backend tourne
docker compose ps
# OU
systemctl status lockpass

# Voir les logs
docker compose logs backend
# OU
journalctl -u lockpass -n 100
```

### Erreur SSL

```bash
# Renouveler le certificat
certbot renew --force-renewal

# Redémarrer nginx
systemctl restart nginx
# OU
docker restart lockpass-frontend
```

### Erreur MongoDB

```bash
# Docker
docker compose logs mongodb

# Local
systemctl status mongod
mongosh --eval "db.adminCommand('ping')"
```

---

## 📞 Résumé des commandes

| Action | Commande |
|--------|----------|
| Déployer (Docker) | `docker compose up -d --build` |
| Déployer (script) | `./deploy.sh` |
| Voir les logs | `docker compose logs -f` |
| Redémarrer | `docker compose restart` |
| Mettre à jour | `git pull && docker compose up -d --build` |
| Backup DB | `docker exec lockpass-mongodb mongodump --out /backup` |

---

<p align="center">
  <strong>Bon déploiement ! 🚀</strong>
</p>

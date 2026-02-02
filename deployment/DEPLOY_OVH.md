# 🚀 Déploiement Local → OVH Cloud (lockpass.online)

Ce guide vous permet de déployer LockInPass depuis votre PC local vers votre serveur OVH **SANS passer par Emergent**.

---

## 📋 Prérequis

### Sur votre PC local :
- Git
- Node.js 18+
- Yarn
- rsync (Mac/Linux) ou WinSCP (Windows)

### Sur votre serveur OVH :
- Ubuntu 22.04 ou Debian 11
- Docker + Docker Compose (recommandé)
- OU Python 3.11 + Node.js + MongoDB + Nginx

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

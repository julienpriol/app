#!/bin/bash
# =============================================================
# Script d'installation initiale du serveur OVH
# =============================================================
# Usage: ssh root@votre-ip "bash -s" < setup-server.sh
# =============================================================

set -e

echo "=========================================="
echo "  LockInPass - Installation serveur OVH  "
echo "=========================================="

# Mettre à jour le système
echo "[1/6] Mise à jour du système..."
apt update && apt upgrade -y

# Installer Docker
echo "[2/6] Installation de Docker..."
if ! command -v docker &> /dev/null; then
    curl -fsSL https://get.docker.com | sh
    systemctl enable docker
    systemctl start docker
fi

# Installer Docker Compose
echo "[3/6] Installation de Docker Compose..."
apt install -y docker-compose-plugin

# Créer le dossier de l'application
echo "[4/6] Création des dossiers..."
mkdir -p /var/www/lockpass
mkdir -p /var/www/lockpass/nginx/ssl

# Installer Certbot pour SSL
echo "[5/6] Installation de Certbot..."
apt install -y certbot

echo "[6/6] Installation terminée!"
echo ""
echo "=========================================="
echo "  Prochaines étapes :                    "
echo "=========================================="
echo ""
echo "1. Obtenir le certificat SSL :"
echo "   certbot certonly --standalone -d lockpass.online"
echo ""
echo "2. Copier les certificats :"
echo "   cp /etc/letsencrypt/live/lockpass.online/fullchain.pem /var/www/lockpass/nginx/ssl/"
echo "   cp /etc/letsencrypt/live/lockpass.online/privkey.pem /var/www/lockpass/nginx/ssl/"
echo ""
echo "3. Cloner votre code :"
echo "   cd /var/www/lockpass"
echo "   git clone https://github.com/VOTRE-USERNAME/lockpass.git ."
echo ""
echo "4. Configurer .env :"
echo "   cp deployment/.env.production .env"
echo "   nano .env"
echo ""
echo "5. Lancer l'application :"
echo "   docker compose -f deployment/docker-compose.yml up -d --build"
echo ""
echo "=========================================="

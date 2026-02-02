#!/bin/bash
# =============================================================
# LockInPass - Script de déploiement vers OVH Cloud
# =============================================================
# Usage: ./deploy.sh
# 
# Prérequis:
#   1. Accès SSH à votre serveur OVH
#   2. Configurer les variables ci-dessous
#   3. Avoir rsync installé localement
# =============================================================

# =============== CONFIGURATION À MODIFIER ===============
SERVER_USER="root"                          # Utilisateur SSH
SERVER_IP="votre-ip-ovh"                    # IP de votre serveur OVH
SERVER_PATH="/var/www/lockpass"             # Chemin sur le serveur
SSH_KEY="~/.ssh/id_rsa"                     # Chemin vers votre clé SSH (optionnel)
DOMAIN="lockpass.online"                    # Votre domaine
# ========================================================

# Couleurs pour les messages
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}   LockInPass - Déploiement OVH Cloud   ${NC}"
echo -e "${GREEN}========================================${NC}"

# Vérifier la configuration
if [ "$SERVER_IP" == "votre-ip-ovh" ]; then
    echo -e "${RED}ERREUR: Configurez SERVER_IP dans ce script${NC}"
    echo "Ouvrez deploy.sh et modifiez les variables de configuration"
    exit 1
fi

# Vérifier que rsync est installé
if ! command -v rsync &> /dev/null; then
    echo -e "${RED}ERREUR: rsync n'est pas installé${NC}"
    echo "Installez-le avec: brew install rsync (Mac) ou apt install rsync (Linux)"
    exit 1
fi

echo -e "\n${YELLOW}[1/6] Build du frontend...${NC}"
cd frontend
yarn build
if [ $? -ne 0 ]; then
    echo -e "${RED}ERREUR: Build frontend échoué${NC}"
    exit 1
fi
cd ..

echo -e "\n${YELLOW}[2/6] Synchronisation des fichiers...${NC}"

# Options SSH
SSH_OPTS="-o StrictHostKeyChecking=no"
if [ -f "$SSH_KEY" ]; then
    SSH_OPTS="$SSH_OPTS -i $SSH_KEY"
fi

# Synchroniser le backend
echo "  → Backend..."
rsync -avz --delete \
    --exclude 'venv' \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    --exclude '.env' \
    --exclude 'rotation_screenshots' \
    -e "ssh $SSH_OPTS" \
    ./backend/ ${SERVER_USER}@${SERVER_IP}:${SERVER_PATH}/backend/

# Synchroniser le frontend build
echo "  → Frontend (build)..."
rsync -avz --delete \
    -e "ssh $SSH_OPTS" \
    ./frontend/build/ ${SERVER_USER}@${SERVER_IP}:${SERVER_PATH}/frontend/build/

echo -e "\n${YELLOW}[3/6] Installation des dépendances sur le serveur...${NC}"
ssh $SSH_OPTS ${SERVER_USER}@${SERVER_IP} << 'ENDSSH'
    cd /var/www/lockpass/backend
    
    # Créer venv si nécessaire
    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi
    
    # Activer et installer
    source venv/bin/activate
    pip install -r requirements.txt --quiet
    
    # Installer Playwright si nécessaire
    playwright install chromium 2>/dev/null || true
ENDSSH

echo -e "\n${YELLOW}[4/6] Redémarrage des services...${NC}"
ssh $SSH_OPTS ${SERVER_USER}@${SERVER_IP} << 'ENDSSH'
    # Redémarrer le backend avec systemd
    sudo systemctl restart lockpass 2>/dev/null || {
        echo "Service systemd non trouvé, tentative avec supervisor..."
        sudo supervisorctl restart lockpass 2>/dev/null || {
            echo "Redémarrage manuel du backend..."
            pkill -f "uvicorn server:app" || true
            cd /var/www/lockpass/backend
            source venv/bin/activate
            nohup uvicorn server:app --host 0.0.0.0 --port 8001 > /var/log/lockpass.log 2>&1 &
        }
    }
ENDSSH

echo -e "\n${YELLOW}[5/6] Vérification du déploiement...${NC}"
sleep 3

# Test de l'API
API_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" https://${DOMAIN}/api/)
if [ "$API_RESPONSE" == "200" ]; then
    echo -e "  → API: ${GREEN}OK (200)${NC}"
else
    echo -e "  → API: ${RED}ERREUR ($API_RESPONSE)${NC}"
fi

# Test du frontend
FRONTEND_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" https://${DOMAIN}/)
if [ "$FRONTEND_RESPONSE" == "200" ]; then
    echo -e "  → Frontend: ${GREEN}OK (200)${NC}"
else
    echo -e "  → Frontend: ${RED}ERREUR ($FRONTEND_RESPONSE)${NC}"
fi

echo -e "\n${YELLOW}[6/6] Terminé!${NC}"
echo -e "${GREEN}========================================${NC}"
echo -e "  Votre app est déployée sur:"
echo -e "  ${GREEN}https://${DOMAIN}${NC}"
echo -e "${GREEN}========================================${NC}"

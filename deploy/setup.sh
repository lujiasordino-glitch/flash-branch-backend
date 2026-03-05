#!/bin/bash
# One-time setup script for Alibaba Cloud ECS (Ubuntu 22.04)
set -e

APP_DIR=/opt/flash-dashboard

echo "=== Installing system dependencies ==="
apt-get update -y
apt-get install -y python3 python3-pip python3-venv nginx git

echo "=== Creating app directory ==="
mkdir -p $APP_DIR
cd $APP_DIR

echo "=== Setting up Python virtual environment ==="
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "=== Copying .env file ==="
if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo ">>> IMPORTANT: Edit /opt/flash-dashboard/.env and set your SECRET_KEY and passwords! <<<"
    echo ""
fi

echo "=== Setting up data directory ==="
mkdir -p data
chown -R www-data:www-data $APP_DIR

echo "=== Fetching initial Feishu data ==="
source .env
FEISHU_APP_ID=$FEISHU_APP_ID FEISHU_APP_SECRET=$FEISHU_APP_SECRET venv/bin/python scripts/fetch_data.py

echo "=== Installing systemd service ==="
cp deploy/flash-dashboard.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable flash-dashboard
systemctl start flash-dashboard

echo "=== Configuring nginx ==="
cp deploy/nginx.conf /etc/nginx/sites-available/flash-dashboard
ln -sf /etc/nginx/sites-available/flash-dashboard /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

echo ""
echo "=== Deploy complete! ==="
echo "Visit: http://$(curl -s ifconfig.me)"
echo "API docs: http://$(curl -s ifconfig.me)/api/docs"
echo ""
echo "Default admin: admin / (password set in .env ADMIN_PASSWORD)"

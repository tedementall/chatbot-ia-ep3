#!/bin/bash
# User data para EC2 (Amazon Linux 2023): instala Docker, clona el repo y levanta el stack.
set -e
dnf install -y docker git openssl
systemctl enable --now docker
mkdir -p /usr/local/lib/docker/cli-plugins
curl -SL https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64 -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
cd /home/ec2-user
git clone https://github.com/TU_USUARIO/chatbot-ia-ep3.git app   # <-- reemplazar
cd app && cp .env.example .env     # editar secretos despues
./deploy/gen_selfsigned.sh
docker compose up -d --build

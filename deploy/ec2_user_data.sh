set -euo pipefail

exec > >(tee -a /var/log/chatbot-bootstrap.log) 2>&1

dnf install -y docker git openssl

systemctl enable --now docker

usermod -aG docker ec2-user

mkdir -p /usr/local/lib/docker/cli-plugins

curl -fSL --retry 3 \
  https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose

chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

mkdir -p /home/ec2-user/chatbot-ia-ep3

chown ec2-user:ec2-user /home/ec2-user/chatbot-ia-ep3

docker --version
docker compose version

echo "Infraestructura preparada correctamente."
echo "Transferir el proyecto y configurar .env antes del despliegue."

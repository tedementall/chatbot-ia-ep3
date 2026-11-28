#!/usr/bin/env bash
# Certificado autofirmado para la demo (en produccion: ACM + ALB o Let's Encrypt).
set -e
mkdir -p deploy/certs
openssl req -x509 -nodes -newkey rsa:2048 -days 90 -subj "/CN=chatbot-ia.local" \
  -keyout deploy/certs/server.key -out deploy/certs/server.crt

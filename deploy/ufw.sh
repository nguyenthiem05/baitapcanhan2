#!/bin/bash
# Chạy trên VPS: bash deploy/ufw.sh [DẢI_MẠNG_ẢO]
# Mặc định dải mạng ảo là 10.10.10.0/24
SUBNET="${1:-10.10.10.0/24}"
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from "$SUBNET" to any port 22 proto tcp
sudo ufw allow 80/tcp
sudo ufw --force enable
sudo ufw status verbose

#!/bin/bash

PORT=16809

PUBLIC_IP=$(curl -s ifconfig.me || curl -s ipinfo.io/ip)

echo "[INFO] Starting Time Sync Server on port $PORT..."
echo "[INFO] Client should connect to: $PUBLIC_IP $PORT"
echo "---------------------------------------------------"

python3 ./TSServer.py

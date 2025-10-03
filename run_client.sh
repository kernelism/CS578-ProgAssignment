#!/bin/bash

SERVER_IP=${1:-127.0.0.1}
PORT=16809

echo "[INFO] Connecting client to $SERVER_IP:$PORT..."
python3 ./TSClient.py $SERVER_IP

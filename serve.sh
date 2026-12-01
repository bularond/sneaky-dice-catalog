#!/bin/sh
# Локальный сервер каталога: http://localhost:8000/site/
cd "$(dirname "$0")" && echo "Открой http://localhost:8000/site/" && exec python3 -m http.server 8000 --bind 127.0.0.1

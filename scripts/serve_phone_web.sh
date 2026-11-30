#!/bin/bash
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IP=$(hostname -I | awk '{print $1}')
IP2=$(hostname -I | awk '{print $2}')
PORT=8080

echo "======================================================="
echo "   Mobile Web Teleop Server"
echo "======================================================="
echo "Open your phone's browser and go to either:"
echo "   http://$IP:$PORT"
if [ -n "$IP2" ]; then
    echo "   http://$IP2:$PORT"
fi
echo "======================================================="
python3 -m http.server $PORT --directory "$DIR/web_client"

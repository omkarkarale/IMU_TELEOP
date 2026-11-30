#!/bin/bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CERT_DIR="$DIR/certs"
mkdir -p "$CERT_DIR"

IP="192.168.189.13"
PORT=8443

# Generate self-signed certificate if not present
if [ ! -f "$CERT_DIR/cert.pem" ] || [ ! -f "$CERT_DIR/key.pem" ]; then
    echo "Generating self-signed HTTPS certificate..."
    openssl req -x509 -newkey rsa:2048 -keyout "$CERT_DIR/key.pem" -out "$CERT_DIR/cert.pem" -days 365 -nodes \
        -subj "/CN=$IP" \
        -addext "subjectAltName=IP:$IP,IP:192.168.0.50,IP:127.0.0.1" 2>/dev/null
fi

echo "======================================================="
echo "   HTTPS Mobile Web Teleop Server (Sensors Enabled)"
echo "======================================================="
echo "On your phone's browser, navigate to:"
echo "   https://$IP:$PORT"
echo ""
echo "NOTE: Because it is a local certificate, your browser"
echo "will say 'Connection is not private'. Tap 'Advanced'"
echo "and then 'Proceed to $IP (unsafe)'."
echo "======================================================="

python3 -c "
import http.server, ssl, os
os.chdir('$DIR/web_client')
server_address = ('0.0.0.0', $PORT)
httpd = http.server.HTTPServer(server_address, http.server.SimpleHTTPRequestHandler)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(certfile='$CERT_DIR/cert.pem', keyfile='$CERT_DIR/key.pem')
httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
httpd.serve_forever()
"

import base64
import json
import os
from pathlib import Path
import socket
import ssl
import struct
import time
import unittest
import urllib.request

from imu_teleop.config import TeleopConfig
from imu_teleop.gateway.websocket_server import WebSocketServer


def _build_masked_ws_frame(text: str) -> bytes:
    payload = text.encode("utf-8")
    mask = b"\x12\x34\x56\x78"
    header = bytearray([0x81])
    length = len(payload)
    if length <= 125:
        header.append(0x80 | length)
    elif length <= 65535:
        header.append(0x80 | 126)
        header.extend(struct.pack("!H", length))
    else:
        header.append(0x80 | 127)
        header.extend(struct.pack("!Q", length))
    header.extend(mask)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return bytes(header) + masked


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TestWebSocketServerAndConfig(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parents[2]
        self.cert = str(self.repo_root / "certs" / "cert.pem")
        self.key = str(self.repo_root / "certs" / "key.pem")
        self.web_root = str(self.repo_root / "web_client")

    def test_config_loads_updated_teleop_limits(self):
        cfg = TeleopConfig()
        self.assertGreaterEqual(cfg.linear_max, 0.5)
        self.assertGreaterEqual(cfg.angular_max, 0.5)

    def test_https_static_and_wss_message(self):
        received = []
        port = _free_port()
        srv = WebSocketServer(
            host="127.0.0.1",
            port=port,
            on_message_callback=received.append,
            ssl_cert=self.cert,
            ssl_key=self.key,
            web_root=self.web_root,
        )
        srv.start()
        try:
            ctx = ssl._create_unverified_context()
            with urllib.request.urlopen(f"https://127.0.0.1:{port}/", context=ctx, timeout=3) as resp:
                self.assertEqual(resp.status, 200)
                body = resp.read().decode("utf-8")
                self.assertIn("Syncro 5", body)
                self.assertIn("mapTiltToBaseXY", body)

            raw_sock = socket.create_connection(("127.0.0.1", port), timeout=3)
            with ctx.wrap_socket(raw_sock, server_hostname="127.0.0.1") as wss:
                key = base64.b64encode(os.urandom(16)).decode("utf-8")
                req = (
                    f"GET /?token=addverb_teleop_secure_key HTTP/1.1\r\n"
                    f"Host: 127.0.0.1:{port}\r\n"
                    f"Upgrade: websocket\r\n"
                    f"Connection: Upgrade\r\n"
                    f"Sec-WebSocket-Key: {key}\r\n"
                    f"Sec-WebSocket-Version: 13\r\n\r\n"
                )
                wss.sendall(req.encode("utf-8"))
                hs = wss.recv(1024).decode("utf-8")
                self.assertIn("101 Switching Protocols", hs)

                sample = json.dumps({"protocol_version": 1, "type": "teleop_input"})
                wss.sendall(_build_masked_ws_frame(sample))

                deadline = time.monotonic() + 2.0
                while not received and time.monotonic() < deadline:
                    time.sleep(0.02)

                self.assertEqual(len(received), 1)
                self.assertEqual(json.loads(received[0])["type"], "teleop_input")
        finally:
            srv.stop()


if __name__ == "__main__":
    unittest.main()

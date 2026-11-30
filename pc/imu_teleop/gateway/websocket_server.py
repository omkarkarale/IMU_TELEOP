"""Pure standard-library RFC 6455 WebSocket Server with optional WSS support."""

import base64
import hashlib
import logging
import os
import socket
import ssl
import struct
import threading
import time
from typing import Callable, Optional

logger = logging.getLogger("WebSocketServer")


class WebSocketServer:
    GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

    def __init__(
        self,
        host: str,
        port: int,
        on_message_callback: Callable[[str], None],
        auth_token: str = "",
        ssl_cert: str = "",
        ssl_key: str = "",
        web_root: str = "",
    ):
        self.host = host
        self.port = port
        self.on_message_callback = on_message_callback
        self.auth_token = auth_token
        self.ssl_cert = ssl_cert
        self.ssl_key = ssl_key
        self.web_root = web_root
        self.ssl_context: Optional[ssl.SSLContext] = None
        self.server_socket: Optional[socket.socket] = None
        self.client_socket: Optional[socket.socket] = None
        self.is_running = False
        self.thread: Optional[threading.Thread] = None
        self.client_lock = threading.Lock()

    @property
    def is_tls_enabled(self) -> bool:
        return self.ssl_context is not None

    def start(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.bind((self.host, self.port))
        sock.listen(8)

        self.server_socket = sock
        if self.ssl_cert and os.path.exists(self.ssl_cert) and self.ssl_key and os.path.exists(self.ssl_key):
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(certfile=self.ssl_cert, keyfile=self.ssl_key)
            self.ssl_context = ctx
            logger.info(f"Secure HTTPS/WSS Server listening on {self.host}:{self.port}")
        else:
            self.ssl_context = None
            logger.info(f"WebSocketServer listening on {self.host}:{self.port}")

        self.is_running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.is_running = False
        with self.client_lock:
            if self.client_socket:
                try:
                    self.client_socket.close()
                except Exception:
                    pass
                self.client_socket = None
        if self.server_socket:
            try:
                self.server_socket.close()
            except Exception:
                pass
            self.server_socket = None

    def _run_loop(self):
        while self.is_running and self.server_socket:
            try:
                self.server_socket.settimeout(0.5)
                try:
                    client, addr = self.server_socket.accept()
                    client.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                except socket.timeout:
                    continue

                threading.Thread(
                    target=self._serve_client,
                    args=(client, addr),
                    daemon=True,
                ).start()

            except Exception as e:
                if self.is_running:
                    logger.debug(f"WebSocket loop event: {e}")
                time.sleep(0.05)

    def _serve_client(self, raw_client: socket.socket, addr):
        client = raw_client
        try:
            client.settimeout(3.0)
            if self.ssl_context is not None:
                client = self.ssl_context.wrap_socket(raw_client, server_side=True)

            if not self._handle_handshake(client, addr):
                try:
                    client.close()
                except Exception:
                    pass
                return

            with self.client_lock:
                if self.client_socket and self.client_socket is not client:
                    try:
                        self.client_socket.close()
                    except Exception:
                        pass
                self.client_socket = client

            self._handle_client_messages(client)
        except (ssl.SSLError, socket.timeout, OSError) as e:
            logger.debug(f"Client connection setup closed from {addr}: {e}")
            try:
                client.close()
            except Exception:
                pass

    def _read_http_request(self, client: socket.socket) -> str:
        buf = bytearray()
        while len(buf) < 16384:
            chunk = client.recv(4096)
            if not chunk:
                break
            buf.extend(chunk)
            if b"\r\n\r\n" in buf:
                break
        return buf.decode("utf-8", errors="ignore")

    def _serve_static_http(self, client: socket.socket, target: str) -> None:
        path = target.split("?", 1)[0]
        if path in ("/", "/index.html") and self.web_root:
            index_file = os.path.join(self.web_root, "index.html")
            if os.path.isfile(index_file):
                with open(index_file, "rb") as f:
                    body = f.read()
                resp = (
                    "HTTP/1.1 200 OK\r\n"
                    "Content-Type: text/html; charset=utf-8\r\n"
                    f"Content-Length: {len(body)}\r\n"
                    "Cache-Control: no-store\r\n"
                    "Connection: close\r\n\r\n"
                ).encode("utf-8") + body
                client.sendall(resp)
                return

        not_found = b"Not Found"
        resp = (
            "HTTP/1.1 404 Not Found\r\n"
            "Content-Type: text/plain; charset=utf-8\r\n"
            f"Content-Length: {len(not_found)}\r\n"
            "Connection: close\r\n\r\n"
        ).encode("utf-8") + not_found
        client.sendall(resp)

    def _handle_handshake(self, client: socket.socket, addr) -> bool:
        try:
            client.settimeout(3.0)
            request = self._read_http_request(client)
            if not request:
                return False

            headers = {}
            lines = request.split("\r\n")
            req_parts = lines[0].split(" ")
            method = req_parts[0].upper() if len(req_parts) >= 1 else ""
            target = req_parts[1] if len(req_parts) >= 2 else "/"

            for line in lines[1:]:
                if ": " in line:
                    k, v = line.split(": ", 1)
                    headers[k.lower()] = v.strip()

            key = headers.get("sec-websocket-key")
            if not key:
                if method == "GET" and self.web_root:
                    self._serve_static_http(client, target)
                return False

            logger.info(f"Accepted WebSocket connection from {addr}")

            if self.auth_token:
                auth_val = headers.get("authorization", "")
                token = headers.get("x-teleop-token", "")
                if not (self.auth_token in auth_val or self.auth_token == token or self.auth_token in lines[0]):
                    logger.warning("WebSocket handshake authentication failed")
                    client.sendall(b"HTTP/1.1 401 Unauthorized\r\n\r\n")
                    return False

            accept_val = base64.b64encode(hashlib.sha1((key + self.GUID).encode("utf-8")).digest()).decode("utf-8")
            response = (
                "HTTP/1.1 101 Switching Protocols\r\n"
                "Upgrade: websocket\r\n"
                "Connection: Upgrade\r\n"
                f"Sec-WebSocket-Accept: {accept_val}\r\n\r\n"
            )
            client.sendall(response.encode("utf-8"))
            return True
        except Exception as e:
            logger.debug(f"Handshake error: {e}")
            return False

    def _handle_client_messages(self, client: socket.socket):
        client.settimeout(0.5)
        while self.is_running:
            try:
                frame = self._read_frame(client)
                if frame is None:
                    break
                opcode, payload = frame
                if opcode == 0x8:
                    break
                elif opcode == 0x9:
                    self._send_frame(client, 0xA, payload)
                elif opcode == 0x1:
                    text = payload.decode("utf-8", errors="ignore")
                    self.on_message_callback(text)
            except (socket.timeout, ssl.SSLWantReadError, ssl.SSLWantWriteError):
                continue
            except Exception:
                break

        with self.client_lock:
            if self.client_socket is client:
                self.client_socket = None
        try:
            client.close()
        except Exception:
            pass
        logger.info("Client session ended")

    def _recv_exact(self, client: socket.socket, length: int) -> Optional[bytes]:
        data = bytearray()
        while len(data) < length:
            try:
                chunk = client.recv(length - len(data))
                if not chunk:
                    return None
                data.extend(chunk)
            except (socket.timeout, ssl.SSLWantReadError, ssl.SSLWantWriteError):
                if not self.is_running:
                    return None
                continue
            except Exception:
                return None
        return bytes(data)

    def _read_frame(self, client: socket.socket) -> Optional[tuple]:
        b1_b2 = self._recv_exact(client, 2)
        if not b1_b2 or len(b1_b2) < 2:
            return None
        b1, b2 = b1_b2[0], b1_b2[1]
        opcode = b1 & 0x0F
        is_masked = (b2 & 0x80) != 0
        payload_len = b2 & 0x7F

        if payload_len == 126:
            ext = self._recv_exact(client, 2)
            if not ext or len(ext) < 2:
                return None
            payload_len = struct.unpack("!H", ext)[0]
        elif payload_len == 127:
            ext = self._recv_exact(client, 8)
            if not ext or len(ext) < 8:
                return None
            payload_len = struct.unpack("!Q", ext)[0]

        mask = None
        if is_masked:
            mask = self._recv_exact(client, 4)
            if not mask or len(mask) < 4:
                return None

        data = self._recv_exact(client, payload_len)
        if data is None:
            return None

        data = bytearray(data)
        if is_masked and mask:
            for i in range(len(data)):
                data[i] ^= mask[i % 4]

        return opcode, bytes(data)

    def _send_frame(self, client: socket.socket, opcode: int, payload: bytes):
        header = bytearray()
        header.append(0x80 | opcode)
        length = len(payload)
        if length <= 125:
            header.append(length)
        elif length <= 65535:
            header.append(126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(127)
            header.extend(struct.pack("!Q", length))
        client.sendall(bytes(header) + payload)

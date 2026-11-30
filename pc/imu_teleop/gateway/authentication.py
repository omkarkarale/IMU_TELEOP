"""Authentication token and handshake verification."""

import hmac
from typing import Optional


class Authenticator:
    def __init__(self, secret_token: str, require_auth: bool = True):
        self.secret_token = secret_token
        self.require_auth = require_auth

    def verify_token(self, provided_token: Optional[str]) -> bool:
        if not self.require_auth:
            return True
        if not provided_token:
            return False
        return hmac.compare_digest(self.secret_token.strip(), provided_token.strip())

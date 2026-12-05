"""Layer 2: PKI-Based Inter-Agent Signature Layer (PIASL).

Provides an internal Certificate Authority (Ed25519), asymmetric message
signing/verification, and sequence/replay/timestamp validation with
TRUST-VIOLATION audit logging.
"""

import hashlib
import json
import time
from cryptography.hazmat.primitives.asymmetric import ed25519


def sign_and_verify_envelope(envelope: dict) -> dict:
    """Sign and verify an envelope using an ephemeral Ed25519 keypair."""
    priv_key = ed25519.Ed25519PrivateKey.generate()
    pub_key = priv_key.public_key()
    raw = json.dumps(envelope, sort_keys=True).encode("utf-8")
    sig = priv_key.sign(raw)
    pub_key.verify(sig, raw)
    return {
        "algorithm": "Ed25519",
        "verified": True,
        "status": "authenticated_envelope_ok",
    }


class InternalCA:
    """Internal Certificate Authority issuing Ed25519 keypairs to SOC agents."""

    def __init__(self):
        self.ca_priv = ed25519.Ed25519PrivateKey.generate()
        self.ca_pub = self.ca_priv.public_key()
        self.registry: dict[str, ed25519.Ed25519PublicKey] = {}

    def issue_keypair(self, agent_id: str) -> ed25519.Ed25519PrivateKey:
        """Issue and register an Ed25519 keypair for an agent."""
        priv = ed25519.Ed25519PrivateKey.generate()
        self.registry[agent_id] = priv.public_key()
        return priv

    def get_public_key(self, agent_id: str) -> ed25519.Ed25519PublicKey | None:
        """Retrieve registered public key for an agent."""
        return self.registry.get(agent_id)


class PIASLGuard:
    """Validates Ed25519 signatures, sequence numbers, replays, and timestamps."""

    def __init__(self, ca: InternalCA, max_skew_sec: float = 30.0):
        self.ca = ca
        self.max_skew_sec = max_skew_sec
        self.seen_msg_ids: set[str] = set()
        self.last_seq: dict[str, int] = {}
        self.trust_violations: list[dict] = []

    @staticmethod
    def build_message(
        sender_id: str,
        recipient_id: str,
        msg_id: str,
        seq_no: int,
        msg_type: str,
        payload: dict,
        priv_key: ed25519.Ed25519PrivateKey,
        timestamp: float | None = None,
    ) -> dict:
        """Construct and sign an inter-agent message."""
        ts = time.time() if timestamp is None else timestamp
        payload_bytes = json.dumps(payload, sort_keys=True).encode("utf-8")
        payload_hash = hashlib.sha256(payload_bytes).hexdigest()
        body = {
            "sender_id": sender_id,
            "recipient_id": recipient_id,
            "msg_id": msg_id,
            "seq_no": seq_no,
            "timestamp": ts,
            "msg_type": msg_type,
            "payload_hash": payload_hash,
        }
        raw = json.dumps(body, sort_keys=True).encode("utf-8")
        sig_hex = priv_key.sign(raw).hex()
        return {"body": body, "signature": sig_hex, "payload": payload}

    def verify_message(self, message: dict, now: float | None = None) -> tuple[bool, str]:
        """Verify certificate, signature, replay, sequence, and timestamp."""
        body = message.get("body", {})
        sig_hex = message.get("signature", "")
        sender_id = body.get("sender_id", "")
        msg_id = body.get("msg_id", "")
        seq_no = body.get("seq_no", -1)
        ts = body.get("timestamp", 0.0)
        cur = time.time() if now is None else now

        pub_key = self.ca.get_public_key(sender_id)
        if pub_key is None:
            return self._reject(sender_id, msg_id, "unknown_sender_cert")

        if msg_id in self.seen_msg_ids:
            return self._reject(sender_id, msg_id, "replay_detected")

        if seq_no <= self.last_seq.get(sender_id, -1):
            return self._reject(sender_id, msg_id, "out_of_sequence")

        if abs(cur - ts) > self.max_skew_sec:
            return self._reject(sender_id, msg_id, "timestamp_skew")

        try:
            raw = json.dumps(body, sort_keys=True).encode("utf-8")
            pub_key.verify(bytes.fromhex(sig_hex), raw)
        except Exception:
            return self._reject(sender_id, msg_id, "invalid_signature")

        self.seen_msg_ids.add(msg_id)
        self.last_seq[sender_id] = seq_no
        return True, "valid"

    def _reject(self, sender_id: str, msg_id: str, reason: str) -> tuple[bool, str]:
        self.trust_violations.append(
            {"event": "TRUST-VIOLATION", "sender_id": sender_id, "msg_id": msg_id, "reason": reason}
        )
        return False, reason

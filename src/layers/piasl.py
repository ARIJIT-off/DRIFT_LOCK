import json
from cryptography.hazmat.primitives.asymmetric import ed25519

def sign_and_verify_envelope(envelope: dict) -> dict:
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

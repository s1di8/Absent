"""Local prototype core for Eye Attendance.

This module deliberately contains no camera or biometric code. It defines the
signed QR payload, per-session random eye challenges, and verifier rules that
the Android prototype will reuse.
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import time
from dataclasses import dataclass, field

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives import serialization

TOKEN_PREFIX = "EA1"
CHALLENGE_STEPS = ("left", "right", "up", "down", "blink", "blink_twice")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64url_decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def canonical_json(payload: dict) -> bytes:
    """Return the exact bytes covered by the Ed25519 signature."""

    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def generate_device_key() -> Ed25519PrivateKey:
    """Generate an ephemeral device key. Callers own secure storage."""

    return Ed25519PrivateKey.generate()


def public_key_bytes(private_key: Ed25519PrivateKey) -> bytes:
    return private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )


def device_key_id(public_key: bytes) -> str:
    return hashlib.sha256(public_key).hexdigest()[:16]


@dataclass(frozen=True)
class Challenge:
    challenge_id: str
    steps: tuple[str, ...]


@dataclass(frozen=True)
class Session:
    session_id: str
    nonce: str
    expires_at: int
    challenge: Challenge


def generate_challenge(length: int = 5) -> Challenge:
    """Generate a fresh random challenge with no immediate repeated step."""

    if length < 3:
        raise ValueError("challenge length must be at least 3")
    steps: list[str] = []
    while len(steps) < length:
        step = secrets.choice(CHALLENGE_STEPS)
        if steps and step == steps[-1]:
            continue
        steps.append(step)
    return Challenge(
        challenge_id=secrets.token_urlsafe(12),
        steps=tuple(steps),
    )


def create_session(
    session_id: str | None = None,
    *,
    ttl_seconds: int = 300,
    now: int | None = None,
) -> Session:
    issued_at = int(time.time()) if now is None else now
    return Session(
        session_id=session_id or secrets.token_urlsafe(12),
        nonce=secrets.token_urlsafe(24),
        expires_at=issued_at + ttl_seconds,
        challenge=generate_challenge(),
    )


def build_payload(
    *,
    session: Session,
    attendee_id: str,
    device_key_id_value: str,
    challenge_result: str = "pass",
    confidence: float = 0.95,
    ttl_seconds: int = 120,
    now: int | None = None,
) -> dict:
    if challenge_result not in {"pass", "fail"}:
        raise ValueError("challenge_result must be pass or fail")
    if not 0 <= confidence <= 1:
        raise ValueError("confidence must be between 0 and 1")
    issued_at = int(time.time()) if now is None else now
    return {
        "v": 1,
        "session_id": session.session_id,
        "session_nonce": session.nonce,
        "attendee_id": attendee_id,
        "challenge_id": session.challenge.challenge_id,
        "challenge_steps": list(session.challenge.steps),
        "challenge_result": challenge_result,
        "confidence": round(confidence, 4),
        "issued_at": issued_at,
        "expires_at": min(issued_at + ttl_seconds, session.expires_at),
        "device_key_id": device_key_id_value,
    }


def sign_payload(payload: dict, private_key: Ed25519PrivateKey) -> str:
    payload_bytes = canonical_json(payload)
    signature = private_key.sign(payload_bytes)
    return ".".join(
        (TOKEN_PREFIX, _b64url_encode(payload_bytes), _b64url_encode(signature))
    )


def decode_token(token: str) -> tuple[dict, bytes, bytes]:
    parts = token.split(".")
    if len(parts) != 3 or parts[0] != TOKEN_PREFIX:
        raise ValueError("invalid token format")
    try:
        payload_bytes = _b64url_decode(parts[1])
        signature = _b64url_decode(parts[2])
        payload = json.loads(payload_bytes.decode("utf-8"))
    except Exception as exc:
        raise ValueError("invalid token encoding") from exc
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    return payload, payload_bytes, signature


@dataclass
class Verifier:
    """Verify signed attendance tokens and reject replay.

    ``public_keys`` maps device key ids to raw Ed25519 public keys. A token is
    consumed only after every check passes, so a failed presentation does not
    burn a valid attendee's one-time proof.
    """

    public_keys: dict[str, bytes]
    _seen: set[str] = field(default_factory=set)

    def verify(
        self,
        token: str,
        *,
        expected_session: Session,
        now: int | None = None,
    ) -> dict:
        payload, payload_bytes, signature = decode_token(token)
        current_time = int(time.time()) if now is None else now

        required = {
            "v",
            "session_id",
            "session_nonce",
            "attendee_id",
            "challenge_id",
            "challenge_steps",
            "challenge_result",
            "confidence",
            "issued_at",
            "expires_at",
            "device_key_id",
        }
        if set(payload) != required:
            raise ValueError("payload fields do not match version 1")
        if payload["v"] != 1:
            raise ValueError("unsupported payload version")
        if payload["session_id"] != expected_session.session_id:
            raise ValueError("session mismatch")
        if not secrets.compare_digest(
            str(payload["session_nonce"]), expected_session.nonce
        ):
            raise ValueError("session nonce mismatch")
        if payload["challenge_id"] != expected_session.challenge.challenge_id:
            raise ValueError("challenge mismatch")
        if tuple(payload["challenge_steps"]) != expected_session.challenge.steps:
            raise ValueError("challenge steps mismatch")
        if payload["challenge_result"] != "pass":
            raise ValueError("challenge was not passed")
        if payload["expires_at"] < current_time:
            raise ValueError("token expired")
        if payload["issued_at"] > current_time + 60:
            raise ValueError("token issued in the future")

        public_key = self.public_keys.get(str(payload["device_key_id"]))
        if public_key is None:
            raise ValueError("unknown device key")
        try:
            Ed25519PublicKey.from_public_bytes(public_key).verify(
                signature, payload_bytes
            )
        except InvalidSignature as exc:
            raise ValueError("invalid signature") from exc

        replay_key = hashlib.sha256(token.encode("ascii")).hexdigest()
        attendee_session_key = (
            f"{payload['session_id']}:{payload['attendee_id']}:"
            f"{payload['session_nonce']}"
        )
        if replay_key in self._seen or attendee_session_key in self._seen:
            raise ValueError("token replay detected")
        self._seen.add(replay_key)
        self._seen.add(attendee_session_key)
        return payload

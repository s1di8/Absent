# Eye Attendance

Attendance proof that cannot be delegated or faked with someone else's photo.

## Idea

A random eye movement challenge is shown on the phone. The person follows the challenge live on camera. The result, time, and device context are sealed into a signed QR code. A verifier scans the QR and checks the signature and challenge result.

## Why

- Attendance cannot be entrusted to a friend.
- A static photo or replayed video fails the random challenge.
- The QR carries the proof, not raw biometric data.

## Status

Private early repository. Product planned for release in mid Q1 2027.

The first local prototype is implemented without camera code: random per-session eye challenges, an Ed25519 signed QR payload, and a verifier that checks the signature, session nonce, challenge, expiry, and replay. No keys are stored in this repository.

Design notes, payload draft, privacy rules, and honest limits live in `docs/DESIGN.md`.

## Local prototype

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
python3 -m eye_attendance.demo
```

The demo generates an ephemeral device key, creates a session and random challenge, signs the attendance payload, and verifies it. The signed token format is `EA1.<base64url-payload>.<base64url-signature>`.

## Roadmap

1. Eye challenge prototype on Android.
2. Signed QR payload format, shared signing core with QR Photo Consistency.
3. Verifier page and API.
4. Pilot with a small team or class.

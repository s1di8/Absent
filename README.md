# Eye Attendance

Attendance proof that cannot be delegated or faked with someone else's photo.

## Idea

A random eye movement challenge is shown on the phone. The person follows the challenge live on camera. The result, time, and device context are sealed into a signed QR code. A verifier scans the QR and checks the signature and challenge result.

## Why

- Attendance cannot be entrusted to a friend.
- A static photo or replayed video fails the random challenge.
- The QR carries the proof, not raw biometric data.

## Status

Private early repository. Product planned for mid Q1 2027, after QR Photo Consistency ships its APK and demo.

Design notes, payload draft, privacy rules, and honest limits live in `docs/DESIGN.md`.

## Roadmap

1. Eye challenge prototype on Android.
2. Signed QR payload format, shared signing core with QR Photo Consistency.
3. Verifier page and API.
4. Pilot with a small team or class.

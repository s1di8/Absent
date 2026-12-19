# Eye Attendance, design notes v0

Status: private early design, 19 December 2026. Product planned for mid Q1 2027, after QR Photo Consistency ships its APK and demo. Nothing here is built yet. Decisions marked open are the owner's to make.

## Problem

Attendance is easy to delegate. A friend signs you in, a static photo or an old video passes a camera check, and a shared QR code can be screenshotted and reused by anyone.

## Idea in one line

Prove a live person was present, without storing their face. A random eye movement challenge runs on the phone, the result is sealed into a signed QR, and a verifier checks the signature, the challenge, and the time window.

## Flow

1. The verifier (teacher, team lead, event desk) opens a session. The session has an id, a 15 minute expiry, and a one time nonce.
2. The attendee scans the session QR or opens the session link on their own phone.
3. The phone shows a random two step eye challenge using four directions only: up, down, right, left. For example right then left. The sequence is generated per attempt, never reused. Two steps keep attendance fast while the random order defeats static photos and replayed video.
4. The front camera checks the eye movement live on the device. Raw video does not leave the phone.
5. On success, the phone shows the word VERIFIED, builds a small payload, signs it, and then shows the signed QR code for the attendee to present. The QR on screen refreshes every 1 minute inside the 15 minute session window, so a screenshot goes stale within a minute while the worker still has time to queue, or sends the code back to the session.
6. The verifier checks the signature, the session nonce, the expiry, and that this attendee has not already checked in. Result: present, with a time stamp.

## Signed payload, draft fields

- version
- session id and session nonce
- attendee id chosen by the organizer, not a national id number
- display name, for example Bang Andi
- employee or student number issued by the organizer, for example 326678-10
- challenge id and challenge result, pass or fail, plus a confidence score
- issued at and expires at, 15 minute window, decided 19 Dec 2026, long enough for a gate queue and short enough to stop screenshot sharing
- device key id, so a lost phone can be revoked
- signature over all fields above

No raw biometric data in the payload. No face image, no eye template, no video. The QR carries proof, not identity documents.

## Privacy rules

- Camera frames are processed on the device and discarded.
- Location is off by default. If an organizer ever needs it, it is opt in per session and shown to the attendee before the challenge starts.
- The organizer sees present or absent and the time. Nothing else.
- Keys belong to the attendee device. Losing a phone means revoking that device key, not losing an account password.

## Threat model, honest limits

What this stops:

- Signing in for a friend who is not there, because the challenge needs a live face on the attendee device.
- Static photo and replayed video, because the challenge sequence is random per attempt.
- Screenshot reuse, because the payload carries a session nonce and a 15 minute expiry.
- Editing the result, because the payload is signed.

What this does not stop yet:

- A rooted or emulated phone faking camera input. Device attestation is a later step, and it must stay optional so cheap phones still work.
- The attendee handing their unlocked phone to someone else in the room. That is a people problem, not a camera problem.
- Coercion. No attendance tool solves that.

Saying these limits out loud is part of the product. A proof tool that hides its limits is not a proof tool.

## Shared core with QR Photo Consistency

Same signing approach, same verifier pattern, same honesty about labels and limits. One product proves a photo is real. This one proves a person was present. Both seal the proof into a QR anyone can check.

## Roadmap

1. Eye challenge prototype on Android, on device only.
2. Signed payload format and verifier page.
3. Session flow for one small class or team pilot.
4. Device key revocation and organizer dashboard, only if the pilot asks for it.

## Open decisions for the owner

- Challenge style decided 19 Dec 2026: two random steps from up, down, right, left.
- Attendee identity decided 19 Dec 2026: display name plus organizer issued employee or student number, for example Bang Andi, 326678-10. No national id number in the payload.
- Pilot target: class, small team, or community event.
- Name: Eye Attendance is a working name only.

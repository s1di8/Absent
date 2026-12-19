import base64
import json
import unittest

from eye_attendance import (
    Verifier,
    build_payload,
    create_session,
    decode_token,
    device_key_id,
    generate_challenge,
    generate_device_key,
    public_key_bytes,
    sign_payload,
)


class EyeAttendanceCoreTests(unittest.TestCase):
    def setUp(self):
        self.now = 1_800_000_000
        self.session = create_session("class-session-1", now=self.now)
        self.private_key = generate_device_key()
        self.public_key = public_key_bytes(self.private_key)
        self.key_id = device_key_id(self.public_key)
        self.verifier = Verifier({self.key_id: self.public_key})

    def make_token(self, **overrides):
        values = {
            "session": self.session,
            "attendee_id": "student-001",
            "device_key_id_value": self.key_id,
            "now": self.now,
        }
        values.update(overrides)
        payload = build_payload(**values)
        return sign_payload(payload, self.private_key)

    def test_valid_token_is_accepted(self):
        payload = self.verifier.verify(
            self.make_token(), expected_session=self.session, now=self.now + 10
        )
        self.assertEqual(payload["attendee_id"], "student-001")
        self.assertEqual(payload["challenge_result"], "pass")
        self.assertNotIn("face", payload)
        self.assertNotIn("video", payload)

    def test_tampered_payload_is_rejected(self):
        token = self.make_token()
        payload, _, signature = decode_token(token)
        payload["attendee_id"] = "student-999"
        tampered_payload = base64.urlsafe_b64encode(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).decode().rstrip("=")
        tampered_signature = base64.urlsafe_b64encode(signature).decode().rstrip("=")
        tampered = f"EA1.{tampered_payload}.{tampered_signature}"
        with self.assertRaisesRegex(ValueError, "invalid signature"):
            self.verifier.verify(
                tampered, expected_session=self.session, now=self.now + 10
            )

    def test_expired_token_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "token expired"):
            self.verifier.verify(
                self.make_token(), expected_session=self.session, now=self.now + 121
            )

    def test_replayed_token_is_rejected(self):
        token = self.make_token()
        self.verifier.verify(token, expected_session=self.session, now=self.now + 10)
        with self.assertRaisesRegex(ValueError, "token replay detected"):
            self.verifier.verify(
                token, expected_session=self.session, now=self.now + 11
            )

    def test_second_token_for_same_attendee_and_session_is_rejected(self):
        self.verifier.verify(
            self.make_token(), expected_session=self.session, now=self.now + 10
        )
        second = self.make_token(confidence=0.99)
        with self.assertRaisesRegex(ValueError, "token replay detected"):
            self.verifier.verify(
                second, expected_session=self.session, now=self.now + 11
            )

    def test_wrong_session_nonce_is_rejected(self):
        other_session = create_session("class-session-1", now=self.now)
        with self.assertRaisesRegex(ValueError, "session nonce mismatch"):
            self.verifier.verify(
                self.make_token(), expected_session=other_session, now=self.now + 10
            )

    def test_failed_challenge_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "challenge was not passed"):
            self.verifier.verify(
                self.make_token(challenge_result="fail"),
                expected_session=self.session,
                now=self.now + 10,
            )

    def test_challenge_has_no_immediate_repeats(self):
        challenge = generate_challenge()
        self.assertEqual(len(challenge.steps), 2)
        self.assertTrue(set(challenge.steps) <= {"up", "down", "right", "left"})
        self.assertTrue(
            all(a != b for a, b in zip(challenge.steps, challenge.steps[1:]))
        )


if __name__ == "__main__":
    unittest.main()

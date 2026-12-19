"""Run a local, camera-free end-to-end demo with an ephemeral key."""

from .core import (
    Verifier,
    build_payload,
    create_session,
    device_key_id,
    generate_device_key,
    public_key_bytes,
    sign_payload,
)


def main() -> None:
    session = create_session("demo-session")
    private_key = generate_device_key()
    public_key = public_key_bytes(private_key)
    key_id = device_key_id(public_key)

    print("Challenge:", " -> ".join(session.challenge.steps))
    payload = build_payload(
        session=session,
        attendee_id="demo-attendee",
        device_key_id_value=key_id,
    )
    token = sign_payload(payload, private_key)
    print("Signed QR payload:", token)

    verifier = Verifier({key_id: public_key})
    verified = verifier.verify(token, expected_session=session)
    print("Verified attendee:", verified["attendee_id"])
    print("Result: present")


if __name__ == "__main__":
    main()

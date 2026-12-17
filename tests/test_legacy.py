import pytest

from legacy import verify_response
from legacy_realm import realm


@pytest.mark.parametrize(
    "status,body,expected",
    [
        (500, b"", 401),
        (302, b"", 401),
        (401, b"record C-17", 401),
        (200, b"C-17", 401),
        (401, b"", 200),
        (200, b"C-18", 200),
    ],
)
def test_invalid_result(status, body, expected):
    with pytest.raises(RuntimeError):
        verify_response(status, body, expected)


def test_archive_requires_passkey(monkeypatch):
    monkeypatch.setenv("OIDC_SECRET", "synthetic")
    monkeypatch.setenv("ENROLL_PASS", "synthetic")
    data = realm()
    (flow,) = data["authenticationFlows"]
    _, client = data["clients"]
    assert client["authenticationFlowBindingOverrides"] == {"browser": flow["id"]}
    assert not client["publicClient"]
    assert client["attributes"]["pkce.code.challenge.method"] == "S256"
    assert data["webAuthnPolicyPasswordlessUserVerificationRequirement"] == "required"
    assert [
        (step["authenticator"], step["requirement"]) for step in flow["authenticationExecutions"]
    ] == [
        ("auth-username-form", "REQUIRED"),
        ("webauthn-authenticator-passwordless", "REQUIRED"),
    ]

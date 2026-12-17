from unittest.mock import Mock

import pytest

from legacy import action_code, check_logout, reference, refresh_value, verify_response
from legacy_realm import BASE, realm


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
    enrollment, client, recovery = data["clients"]
    assert enrollment["fullScopeAllowed"] is False
    assert data["clientScopeMappings"] == {
        "account": [{"client": "enroll", "roles": ["view-profile"]}]
    }
    assert recovery["authenticationFlowBindingOverrides"] == {"browser": flow["id"]}
    assert recovery["attributes"]["pkce.code.challenge.method"] == "S256"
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


def test_reference_selects_only_the_lost_device():
    identifier = "00000000-0000-4000-8000-000000000001"
    lost = {"credential": {"userLabel": "Primary", "id": identifier}}
    spare = {"credential": {"userLabel": "Spare", "id": identifier[:-1] + "2"}}
    assert reference([{"userCredentialMetadatas": [spare, lost]}], "Primary") == identifier


@pytest.mark.parametrize("ids", [[], ["invalid"], [None], ["0" * 32], ["a" * 36, "b" * 36]])
def test_reference_rejects_ambiguous_or_invalid_devices(ids):
    rows = [{"credential": {"userLabel": "Primary", "id": key}} for key in ids]
    with pytest.raises(ValueError):
        reference([{"userCredentialMetadatas": rows}], "Primary")


@pytest.mark.parametrize(
    "query",
    [
        "state=other&code=a&kc_action_status=success",
        "state=s&code=a&kc_action_status=cancelled",
        "state=s&code=a",
        "state=s&code=&kc_action_status=success",
        "state=s&code=a&code=b&kc_action_status=success",
        "state=s&code=a&error=denied&kc_action_status=success",
    ],
)
def test_failed_action_stops_recovery(query):
    with pytest.raises(RuntimeError):
        action_code(BASE + "/enrolled?" + query, "s")


@pytest.mark.parametrize("token", [None, 42, "", " ", "a b", "a\n", "é"])
def test_missing_or_unusable_refresh_token(token):
    with pytest.raises(RuntimeError):
        refresh_value(200, {"refresh_token": token})


@pytest.mark.parametrize(
    "initial,logout,final,error",
    [
        (401, 204, 400, "invalid_grant"),
        (200, 302, 400, "invalid_grant"),
        (200, 204, 200, "invalid_grant"),
        (200, 204, 400, "invalid_client"),
        (200, 204, 500, "invalid_grant"),
    ],
)
def test_reject_ambiguous_logout(initial, logout, final, error):
    page = Mock()
    before = Mock(status=initial)
    before.json.return_value = {"refresh_token": "new"}
    after = Mock(status=final)
    after.json.return_value = {"error": error}
    page.request.post.side_effect = [before, Mock(status=logout), after]
    with pytest.raises(RuntimeError):
        check_logout(page, "original")

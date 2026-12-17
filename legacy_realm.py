"""Generate a disposable Keycloak realm with separate enrollment and sign-in paths."""

import json
import os
import uuid
from pathlib import Path

USER = "worker"
BASE = "http://localhost:8081"


def realm() -> dict:
    """Require a passwordless WebAuthn assertion for every archive login."""
    flow = str(uuid.uuid4())
    return {
        "realm": "lab",
        "enabled": True,
        "sslRequired": "none",
        "webAuthnPolicyPasswordlessRpId": "localhost",
        "webAuthnPolicyPasswordlessUserVerificationRequirement": "required",
        "webAuthnPolicyPasswordlessRequireResidentKey": "Yes",
        "authenticationFlows": [
            {
                "id": flow,
                "alias": "archive-passkey",
                "providerId": "basic-flow",
                "topLevel": True,
                "builtIn": False,
                "authenticationExecutions": [
                    {
                        "authenticator": name,
                        "requirement": "REQUIRED",
                        "priority": index,
                        "authenticatorFlow": False,
                    }
                    for index, name in enumerate(
                        ("auth-username-form", "webauthn-authenticator-passwordless"), 1
                    )
                ],
            }
        ],
        "clients": [
            {
                "clientId": "enroll",
                "publicClient": True,
                "fullScopeAllowed": False,
                "protocolMappers": [
                    {
                        "name": "account-api",
                        "protocol": "openid-connect",
                        "protocolMapper": "oidc-audience-mapper",
                        "config": {
                            "included.client.audience": "account",
                            "access.token.claim": "true",
                            "id.token.claim": "false",
                        },
                    }
                ],
                "redirectUris": [BASE + "/enrolled"],
                "attributes": {"pkce.code.challenge.method": "S256"},
            },
            {
                "clientId": "archive",
                "publicClient": False,
                "secret": os.environ["OIDC_SECRET"],
                "redirectUris": [BASE + "/oauth2/callback"],
                "attributes": {"pkce.code.challenge.method": "S256"},
                "authenticationFlowBindingOverrides": {"browser": flow},
            },
            {
                "clientId": "recover",
                "publicClient": True,
                "redirectUris": [BASE + "/enrolled"],
                "attributes": {"pkce.code.challenge.method": "S256"},
                "authenticationFlowBindingOverrides": {"browser": flow},
            },
        ],
        "clientScopeMappings": {"account": [{"client": "enroll", "roles": ["view-profile"]}]},
        "users": [
            {
                "username": USER,
                "clientRoles": {"account": ["view-profile"]},
                "enabled": True,
                "emailVerified": True,
                "email": USER + "@example.invalid",
                "firstName": "Test",
                "lastName": "Worker",
                "credentials": [{"type": "password", "value": os.environ["ENROLL_PASS"]}],
                "requiredActions": ["webauthn-register-passwordless"],
            }
        ],
    }


if __name__ == "__main__":
    Path("/realm/lab-realm.json").write_text(json.dumps(realm()))

"""Browser-based WebAuthn ceremony using ephemeral, virtual devices."""

import json
from collections.abc import Callable
from dataclasses import dataclass

from playwright.sync_api import Browser, Page, sync_playwright
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    options_to_json,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import bytes_to_base64url
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from evidence import Decision, Evidence

HOST = "municipality.test"
ORIGIN = "https://" + HOST
USER = "caseworker-7"


@dataclass
class Registration:
    public_key: bytes
    count: int


def device(browser: Browser) -> Page:
    """Create one isolated browser profile and an empty virtual FIDO2 device."""
    page = browser.new_page()
    page.route(
        "**/*", lambda route: route.fulfill(content_type="text/html", body="<title>Lab</title>")
    )
    page.goto(ORIGIN)
    attach_device(page)
    return page


def attach_device(page: Page) -> Callable[[], None]:
    """Attach an empty, verified device and return a lab-only unplug action."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("WebAuthn.enable")
    options = {
        "protocol": "ctap2",
        "transport": "internal",
        "hasResidentKey": True,
        "hasUserVerification": True,
        "isUserVerified": True,
        "automaticPresenceSimulation": True,
    }
    device_id = cdp.send("WebAuthn.addVirtualAuthenticator", {"options": options})[
        "authenticatorId"
    ]

    def unplug() -> None:
        cdp.send("WebAuthn.removeVirtualAuthenticator", {"authenticatorId": device_id})
        cdp.detach()

    return unplug


class Registry:
    def __init__(self) -> None:
        self.active: dict[str, Registration] = {}

    def enroll(self, page: Page) -> str:
        """Register a discoverable credential after an assumed identity check."""
        options = generate_registration_options(
            rp_id=HOST,
            rp_name="Lindevoort",
            user_name=USER,
            user_id=USER.encode(),
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.REQUIRED,
                user_verification=UserVerificationRequirement.REQUIRED,
            ),
            timeout=10000,
        )
        result = page.evaluate(
            """async input => {
            const publicKey = PublicKeyCredential.parseCreationOptionsFromJSON(input);
            return (await navigator.credentials.create({publicKey})).toJSON();
        }""",
            json.loads(options_to_json(options)),
        )
        entry = verify_registration_response(
            credential=result,
            expected_challenge=options.challenge,
            expected_rp_id=HOST,
            expected_origin=ORIGIN,
            require_user_verification=True,
        )
        key = bytes_to_base64url(entry.credential_id)
        if key in self.active:
            raise ValueError("Duplicate registration")
        self.active[key] = Registration(entry.credential_public_key, entry.sign_count)
        return key

    def authenticate(self, page: Page) -> bool:
        """Request a fresh user-verified assertion and verify it against active records."""
        options = generate_authentication_options(
            rp_id=HOST, user_verification=UserVerificationRequirement.REQUIRED, timeout=10000
        )
        response = page.evaluate(
            """async input => {
            const publicKey = PublicKeyCredential.parseRequestOptionsFromJSON(input);
            return (await navigator.credentials.get({publicKey})).toJSON();
        }""",
            json.loads(options_to_json(options)),
        )
        record = self.active.get(response["id"])
        if record is None:
            return False
        result = verify_authentication_response(
            credential=response,
            expected_challenge=options.challenge,
            expected_rp_id=HOST,
            expected_origin=ORIGIN,
            credential_public_key=record.public_key,
            credential_current_sign_count=record.count,
            require_user_verification=True,
        )
        record.count = result.new_sign_count
        return True

    def recover(self, spare: Page, replacement: Page) -> bool:
        if not self.authenticate(spare):
            return False
        self.enroll(replacement)
        return True


def run() -> None:
    log = Evidence("identity-passkeys")
    registry = Registry()

    def check(task: str, actual: bool, expected: bool, en: str, nl: str) -> None:
        log.record(Decision(USER, task, "case-portal", actual, "verified_device"), expected, en, nl)

    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        primary, spare, replacement = [device(browser) for _ in range(3)]
        old = registry.enroll(primary)
        check(
            "sign_in",
            registry.authenticate(primary),
            True,
            "First passkey verified.",
            "Eerste passkey geverifieerd.",
        )
        registry.enroll(spare)
        check(
            "backup",
            registry.authenticate(spare),
            True,
            "Second device ready.",
            "Tweede apparaat gereed.",
        )
        del registry.active[old]
        check(
            "lost",
            registry.authenticate(primary),
            False,
            "Removed device refused.",
            "Verwijderd apparaat geweigerd.",
        )
        check(
            "recover",
            registry.recover(primary, replacement),
            False,
            "The removed device cannot authorize a replacement.",
            "Verwijderd apparaat mag geen vervanging autoriseren.",
        )
        check(
            "recover",
            registry.recover(spare, replacement),
            True,
            "The spare passkey authorizes registration.",
            "Reserveapparaat bevestigt de registratie.",
        )
        check(
            "step_up",
            registry.authenticate(replacement),
            True,
            "Fresh verification for administration.",
            "Nieuwe verificatie voor beheer.",
        )
        browser.close()
    if len(registry.active) != 2 or old in registry.active:
        raise RuntimeError("Incorrect active device inventory")


if __name__ == "__main__":
    run()

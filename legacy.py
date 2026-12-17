"""Exercise an NGINX-protected archive in a real, local OIDC browser flow."""

import hashlib
import os
import secrets
import time
from collections.abc import Callable
from http.client import HTTPConnection
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import UUID

from playwright.sync_api import Error as BrowserError
from playwright.sync_api import Page, sync_playwright
from webauthn.helpers import bytes_to_base64url

from demo import attach_device
from legacy_realm import BASE, USER


def ready() -> None:
    """Wait for the gateway and the OIDC proxy before testing any decision."""
    for _ in range(60):
        client = HTTPConnection("127.0.0.1", 8081, timeout=3)
        try:
            client.request("GET", "/ready")
            if client.getresponse().status == 200:
                return
        except ConnectionRefusedError:
            pass  # The gateway may still be starting. Fail at the deadline below.
        finally:
            client.close()
        time.sleep(0.5)
    raise TimeoutError("Check NGINX and OAuth2 Proxy readiness on the lab network")


def begin(page: Page, client: str, action: str) -> tuple[str, str]:
    """Start an application-initiated action in the isolated lab."""
    verifier = secrets.token_urlsafe(48)
    state = secrets.token_urlsafe()
    query = urlencode(
        {
            "client_id": client,
            "kc_action": action,
            "redirect_uri": BASE + "/enrolled",
            "response_type": "code",
            "scope": "openid",
            "state": state,
            "code_challenge_method": "S256",
            "code_challenge": bytes_to_base64url(hashlib.sha256(verifier.encode()).digest()),
        }
    )
    page.goto("http://localhost:8080/realms/lab/protocol/openid-connect/auth?" + query)
    return state, verifier


def finish(page: Page, state: str) -> str:
    """Verify the action response and bind it to a single initiated login."""
    page.wait_for_url(BASE + "/enrolled?**")
    code = action_code(page.url, state)
    page.context.clear_cookies()
    return code


def action_code(url: str, state: str) -> str:
    """Only accept a successful callback for the initiated login."""
    location = urlsplit(url)
    if location._replace(query="").geturl() != BASE + "/enrolled":
        raise RuntimeError("Unexpected callback location")
    values = parse_qs(location.query, keep_blank_values=True)
    if values.get("state") != [state] or "error" in values:
        raise RuntimeError("Unexpected action response")
    codes = values.get("code", [])
    if values.get("kc_action_status") != ["success"] or len(codes) != 1 or not codes[0]:
        raise RuntimeError("Keycloak did not confirm the requested action")
    return codes[0]


def enroll(page: Page, label: str) -> tuple[str, str]:
    """Keep the enrollment reference and refresh token in memory for the loss test."""
    state, verifier = begin(page, "enroll", "webauthn-register-passwordless")
    page.locator("#username").fill(USER)
    page.locator("#password").fill(os.environ["ENROLL_PASS"])
    page.locator("#kc-login").click()
    page.once("dialog", lambda dialog: dialog.accept(label))
    page.locator("#registerWebAuthn").click()
    code = finish(page, state)
    root = "http://localhost:8080/realms/lab"
    response = page.request.post(
        root + "/protocol/openid-connect/token",
        form={
            "code": code,
            "client_id": "enroll",
            "code_verifier": verifier,
            "redirect_uri": BASE + "/enrolled",
            "grant_type": "authorization_code",
        },
        max_redirects=0,
    )
    if response.status != 200:
        raise RuntimeError(f"Enrollment exchange returned HTTP {response.status}")
    credentials = page.request.get(
        root + "/account/credentials?type=webauthn-passwordless",
        headers={
            "Accept": "application/json",
            "Authorization": "Bearer " + response.json()["access_token"],
        },
        max_redirects=0,
    )
    if credentials.status != 200:
        raise RuntimeError(f"Credential list returned HTTP {credentials.status}")
    return reference(credentials.json(), label), refresh_value(response.status, response.json())


def refresh_value(status: int, body: dict) -> str:
    """Require a successful token exchange with a usable refresh token."""
    token = body.get("refresh_token")
    if status != 200 or not isinstance(token, str) or not token or not token.isprintable():
        raise RuntimeError(f"Expected a refresh token, got HTTP {status}")
    if not token.isascii() or " " in token:
        raise RuntimeError("Invalid refresh token format")
    return token


def check_logout(page: Page, refresh: str) -> None:
    """Test the original enrollment session after key removal and explicit logout."""
    root = "http://localhost:8080/realms/lab/protocol/openid-connect"
    form: dict[str, str | float | bool] = {
        "client_id": "enroll",
        "grant_type": "refresh_token",
        "refresh_token": refresh,
    }
    before = page.request.post(root + "/token", form=form, max_redirects=0)
    form["refresh_token"] = refresh_value(before.status, before.json())
    logout = page.request.post(
        root + "/logout",
        form={"client_id": "enroll", "refresh_token": form["refresh_token"]},
        max_redirects=0,
    )
    if logout.status != 204:
        raise RuntimeError(f"Keycloak logout returned HTTP {logout.status}")
    after = page.request.post(root + "/token", form=form, max_redirects=0)
    if after.status != 400 or after.json().get("error") != "invalid_grant":
        raise RuntimeError("Expected an explicit invalid_grant after Keycloak logout")
    print("Keycloak · refresh 200 → logout 204 → refresh 400 (invalid_grant)", flush=True)


def reference(groups: list[dict], label: str) -> str:
    """Require a single Keycloak identifier for this device label."""
    matches = [
        meta["credential"]["id"]
        for group in groups
        for meta in group["userCredentialMetadatas"]
        if meta["credential"]["userLabel"] == label
    ]
    if len(matches) != 1 or not isinstance(matches[0], str) or str(UUID(matches[0])) != matches[0]:
        raise ValueError("Missing or ambiguous passkey reference")
    return matches[0]


def challenge(page: Page) -> set[str]:
    """Observe the relying party's allowed credential IDs without recording them."""
    page.locator("#username").fill(USER)
    page.locator("#kc-login").click()
    page.locator("#authenticateWebAuthnButton").wait_for()
    fields = page.locator("input[name=authn_use_chk]")
    return {element.input_value() for element in fields.all()}


def inspect_archive(page: Page) -> set[str]:
    """Start a fresh sign-in and return the passkey choices before verification."""
    page.context.clear_cookies()
    page.goto(BASE + "/oauth2/start?rd=/archive")
    return challenge(page)


def open_archive(page: Page) -> None:
    """Finish the challenge and verify the actual archive response."""
    page.locator("#authenticateWebAuthnButton").click()
    page.wait_for_url(BASE + "/archive")
    check(page, 200)
    page.context.clear_cookies()
    check(page, 401)


def recover(primary: Page, spare: Page, lost: str, original: set[str]) -> set[str]:
    """Authorize removal with the spare passkey and verify the next challenge."""
    backup, _ = enroll(spare, "Spare")
    if lost == backup or len(original) != 1:
        raise RuntimeError("Expected distinct passkeys")
    state, _ = begin(spare, "recover", "delete_credential:" + lost)
    available = challenge(spare)
    if len(available) != 2 or not original < available:
        raise RuntimeError("Keycloak did not offer both passkeys")
    spare.locator("#authenticateWebAuthnButton").click()
    spare.locator("#kc-accept").click()
    finish(spare, state)
    if inspect_archive(primary) != available - original:
        raise RuntimeError("Lost passkey still offered")
    check(primary, 401)
    if inspect_archive(spare) != available - original:
        raise RuntimeError("Spare passkey unavailable")
    open_archive(spare)
    return available - original


def replace_device(
    page: Page, unplug: Callable[[], None], remaining: set[str], original: set[str]
) -> None:
    """Use the spare for authorization, then switch to an empty virtual authenticator."""
    state, _ = begin(page, "recover", "webauthn-register-passwordless")
    if challenge(page) != remaining:
        raise RuntimeError("Expected only the spare to authorize replacement")
    page.locator("#authenticateWebAuthnButton").click()
    page.locator("#registerWebAuthn").wait_for()
    unplug()
    attach_device(page)
    page.once("dialog", lambda dialog: dialog.accept("Replacement"))
    page.locator("#registerWebAuthn").click()
    finish(page, state)
    choices = inspect_archive(page)
    if not remaining < choices or len(choices) != 2 or choices & original:
        raise RuntimeError("Expected the spare and a new credential only")
    open_archive(page)


def verify_response(status: int, content: bytes, expected: int) -> None:
    """Accept an exact report or a denial containing no report data."""
    allowed = expected == status == 200 and content == b"C-17"
    denied = expected == status == 401 and b"C-17" not in content
    if not (allowed or denied):
        raise RuntimeError(f"Archive check failed: HTTP {status}, expected {expected}")


def check(page: Page, expected: int) -> None:
    """Check both the status and the protected content without following redirects."""
    result = page.request.get(BASE + "/archive", max_redirects=0)
    verify_response(result.status, result.body(), expected)
    print(f"NGINX /archive · HTTP {expected}", flush=True)


def run() -> None:
    """Verify archive access across enrollment, sign-in and loss of the first device."""
    ready()
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        page = browser.new_page()
        page.set_default_timeout(10000)
        attach_device(page)
        check(page, 401)
        lost, refresh = enroll(page, "Primary")
        dutch = os.getenv("LANGUAGE") == "nl"
        print("Keycloak · passkey geregistreerd" if dutch else "Keycloak · passkey registered")
        check(page, 401)
        original = inspect_archive(page)
        open_archive(page)
        print("Keycloak · passkey geverifieerd" if dutch else "Keycloak · passkey verified")
        spare = browser.new_page()
        spare.set_default_timeout(10000)
        unplug = attach_device(spare)
        remaining = recover(page, spare, lost, original)
        print(
            "Keycloak · alleen de reservesleutel werkt"
            if dutch
            else "Keycloak · only the spare passkey remains"
        )
        check_logout(page, refresh)
        replace_device(spare, unplug, remaining, original)
        print(
            "Keycloak · vervangende passkey geverifieerd"
            if dutch
            else "Keycloak · replacement passkey verified"
        )
        browser.close()


if __name__ == "__main__":
    try:
        run()
    except BrowserError as exc:
        # Playwright tracebacks may include temporary authorization codes and form values.
        raise SystemExit(
            f"Legacy sign-in failed ({type(exc).__name__}). Check the lab flow."
        ) from None

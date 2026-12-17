"""Exercise an NGINX-protected archive in a real, local OIDC browser flow."""

import hashlib
import os
import secrets
import time
from http.client import HTTPConnection
from urllib.parse import parse_qs, urlencode, urlsplit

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


def enroll(page: Page) -> None:
    """Bootstrap the synthetic account and register a virtual passkey."""
    verifier = secrets.token_urlsafe(48)
    state = secrets.token_urlsafe()
    query = urlencode(
        {
            "client_id": "enroll",
            "redirect_uri": BASE + "/enrolled",
            "response_type": "code",
            "scope": "openid",
            "state": state,
            "code_challenge_method": "S256",
            "code_challenge": bytes_to_base64url(hashlib.sha256(verifier.encode()).digest()),
        }
    )
    page.goto("http://localhost:8080/realms/lab/protocol/openid-connect/auth?" + query)
    page.locator("#username").fill(USER)
    page.locator("#password").fill(os.environ["ENROLL_PASS"])
    page.locator("#kc-login").click()
    page.on("dialog", lambda dialog: dialog.accept("Lab"))
    page.locator("#registerWebAuthn").click()
    page.wait_for_url(BASE + "/enrolled?**")
    values = parse_qs(urlsplit(page.url).query)
    if values.get("state") != [state] or len(values.get("code", [])) != 1:
        raise RuntimeError("Unexpected enrollment response")
    page.context.clear_cookies()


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
    """Verify access before registration, after sign-in and without cookies."""
    ready()
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()
        page = browser.new_page()
        page.set_default_timeout(10000)
        attach_device(page)
        check(page, 401)
        enroll(page)
        dutch = os.getenv("LANGUAGE") == "nl"
        print("Keycloak · passkey geregistreerd" if dutch else "Keycloak · passkey registered")
        check(page, 401)
        page.goto(BASE + "/oauth2/start?rd=/archive")
        page.locator("#username").fill(USER)
        page.locator("#kc-login").click()
        page.locator("#authenticateWebAuthnButton").click()
        page.wait_for_url(BASE + "/archive")
        print("Keycloak · passkey geverifieerd" if dutch else "Keycloak · passkey verified")
        check(page, 200)
        page.context.clear_cookies()
        check(page, 401)
        browser.close()


if __name__ == "__main__":
    try:
        run()
    except BrowserError as exc:
        # Playwright tracebacks may include temporary authorization codes and form values.
        raise SystemExit(
            f"Legacy sign-in failed ({type(exc).__name__}). Check the lab flow."
        ) from None

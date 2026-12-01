"""Browser screenshots for the evidence pack (pages that need no password).

Drives the installed Microsoft Edge (Playwright channel "msedge", fresh profile, no saved logins)
and waits until each page has really rendered. Run: python evidence/tools/web_shots.py
"""
import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = "https://keycloak.taild690d0.ts.net"

SHOTS = [
    # (file, url, text to wait for)
    ("part1-identity/BF-01_gitea-login.png", f"{K}:8001/user/login", "keycloak"),
    ("part1-identity/BF-01_gitea-redirects-to-keycloak.png", f"{K}:8001/user/oauth2/keycloak", "Sign in to your account"),
    ("part1-identity/BF-01_grafana-login.png", f"{K}:8002/login", "Keycloak"),
    ("part1-identity/BF-01_grafana-redirects-to-keycloak.png", f"{K}:8002/login/generic_oauth", "Sign in to your account"),
    ("part1-identity/BF-01_wikijs-login.png", f"{K}:8003/login", "Keycloak"),
    ("part1-identity/BF-01_keycloak-account-login.png", f"{K}/realms/zerotrust/account", "Sign in to your account"),
    ("part2-network/BF-07_ziti-admin-console-login.png", "https://ziti.taild690d0.ts.net:1280/zac/", None),
    ("part3-monitoring/BF-12_wazuh-dashboard-login.png", "https://192.168.88.30/", "Log in"),
]


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        only = sys.argv[1:]
        for fn, url, wait_text in SHOTS:
            if only and not any(o in fn for o in only):
                continue
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, ignore_https_errors=True,
                                      device_scale_factor=1.5)
            page = ctx.new_page()
            try:
                page.goto(url, wait_until="commit", timeout=60000)
                if wait_text:
                    page.get_by_text(wait_text, exact=False).first.wait_for(timeout=120000)
                page.wait_for_timeout(2500)
                out = os.path.join(ROOT, fn)
                page.screenshot(path=out)
                print(f"ok    {fn}   ({page.url[:90]})")
            except Exception as e:
                print(f"FAIL  {fn}: {type(e).__name__}: {str(e).splitlines()[0][:120]}  url={page.url[:70]}")
                try:
                    page.screenshot(path=os.path.join(os.environ.get("TEMP", "."), "zt-fail.png"))
                    print("      title:", page.title()[:80], "| body:", page.inner_text("body")[:160].replace("\n", " "))
                except Exception as e2:
                    print("      (no page)", e2)
            finally:
                ctx.close()
        browser.close()


if __name__ == "__main__":
    sys.exit(main())

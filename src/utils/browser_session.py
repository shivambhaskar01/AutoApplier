"""
Token provider backed by a persistent Chrome profile.

Chrome keeps the Naukri session alive on disk. Loading a Naukri page makes
the site's own JS refresh nauk_at using nauk_rt, so we only read the fresh
cookies and hand them to NaukriLoginClient.login_with_cookies().

One-time setup (visible browser, you log in by hand, captcha included):
    python browser_login.py

Normal runs (opens a Chrome window briefly, no interaction needed):
    get_tokens()

Headless is NOT the default: Naukri's bot protection returns "Access Denied"
to headless Chrome on the profile page. NAUKRI_HEADLESS=1 opts in anyway.
"""
import base64
import json
import os
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

PROFILE_DIR = os.path.abspath(
    os.getenv("NAUKRI_CHROME_PROFILE", ".chrome_profile")
)
HOME_URL = "https://www.naukri.com/mnjuser/homepage"
LOGIN_URL = "https://www.naukri.com/nlogin/login"

# Token must stay valid at least this long (seconds) to be accepted.
MIN_REMAINING = 300


class BrowserSessionError(Exception):
    pass


def _jwt_exp(token):
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        return json.loads(base64.urlsafe_b64decode(payload)).get("exp") or 0
    except Exception:
        return 0


def _make_driver(headless):
    opts = Options()
    opts.add_argument(f"--user-data-dir={PROFILE_DIR}")
    opts.add_argument("--window-size=1280,900")
    if headless:
        opts.add_argument("--headless=new")
    # Selenium Manager downloads a matching chromedriver automatically.
    return webdriver.Chrome(options=opts)


def _read_tokens(driver):
    cookies = {c["name"]: c["value"] for c in driver.get_cookies()}
    return cookies.get("nauk_at"), cookies.get("nauk_rt")


def _valid(at):
    return bool(at) and _jwt_exp(at) > time.time() + MIN_REMAINING


def get_tokens(headless=None, wait_seconds=45):
    """
    Return (nauk_at, nauk_rt) from the persistent profile.

    Raises BrowserSessionError if the profile is not logged in. Run
    browser_login.py to fix that.
    """
    if headless is None:
        headless = os.getenv("NAUKRI_HEADLESS", "0") == "1"

    os.makedirs(PROFILE_DIR, exist_ok=True)
    driver = _make_driver(headless)
    try:
        driver.get(HOME_URL)
        deadline = time.time() + wait_seconds
        while time.time() < deadline:
            at, rt = _read_tokens(driver)
            if _valid(at) and "nlogin" not in driver.current_url:
                return at, rt
            time.sleep(1)
        raise BrowserSessionError(
            "Chrome profile is not logged in to Naukri (or the session "
            "lapsed). Run: python browser_login.py"
        )
    finally:
        driver.quit()


def interactive_login(timeout=600):
    """Open a visible Chrome window and wait until the user has logged in."""
    os.makedirs(PROFILE_DIR, exist_ok=True)
    driver = _make_driver(headless=False)
    try:
        driver.get(LOGIN_URL)
        print("Log in to Naukri in the browser window (solve any captcha).")
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                at, _ = _read_tokens(driver)
            except Exception:
                raise BrowserSessionError("Browser was closed before login finished")
            if _valid(at) and "nlogin" not in driver.current_url:
                # Let the site finish writing its cookies to the profile.
                time.sleep(5)
                return True
            time.sleep(2)
        raise BrowserSessionError("Timed out waiting for login")
    finally:
        driver.quit()

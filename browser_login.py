"""One-time (or occasional) manual login that seeds the persistent Chrome profile."""
from src.utils.browser_session import PROFILE_DIR, interactive_login

if __name__ == "__main__":
    interactive_login()
    print(f"Logged in. Session saved in {PROFILE_DIR}")

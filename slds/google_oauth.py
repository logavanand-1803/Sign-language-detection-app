"""Optional Google sign-in helpers (not wired into the UI yet).

Needs: pip install google-auth-oauthlib google-auth-httplib2 and a
google_credentials.json (Desktop OAuth client) from Google Cloud Console."""

import os
import re
import time

from slds.config import GOOGLE_CREDS_FILE
from slds.managers.auth import auth_manager


GOOGLE_SCOPES = [
    'openid',
    'https://www.googleapis.com/auth/userinfo.email',
    'https://www.googleapis.com/auth/userinfo.profile',
]

def google_oauth_login():
    """
    Opens browser for Google OAuth, returns (email, name) on success or raises.
    Requires google-auth-oauthlib to be installed.
    """
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        import google.auth.transport.requests as goog_req
        import urllib.request as ur
    except ImportError:
        raise RuntimeError(
            "Google Auth libraries not installed.\n\n"
            "Run:  pip install google-auth-oauthlib google-auth-httplib2\n\n"
            "Then place  google_credentials.json  (Desktop OAuth client)\n"
            "downloaded from Google Cloud Console, in the app folder.")

    if not os.path.exists(GOOGLE_CREDS_FILE):
        raise RuntimeError(
            "google_credentials.json  not found.\n\n"
            "Steps:\n"
            "1. Go to: console.cloud.google.com\n"
            "2. Create project → Enable 'People API'\n"
            "3. Credentials → Create OAuth 2.0 Client ID (Desktop app)\n"
            "4. Download JSON → rename to  google_credentials.json\n"
            "5. Place in the same folder as this script.")

    flow = InstalledAppFlow.from_client_secrets_file(GOOGLE_CREDS_FILE, GOOGLE_SCOPES)
    creds = flow.run_local_server(port=0, prompt='consent', authorization_prompt_message='')
    session = goog_req.AuthorizedSession(creds)
    resp = session.get('https://www.googleapis.com/oauth2/v2/userinfo')
    info = resp.json()
    email = info.get('email', '')
    name  = info.get('name',  email.split('@')[0] if email else 'google_user')
    return email, name


def google_auto_register_or_login(email, name, role='user'):
    """
    After Google OAuth: auto-register if new, or login if existing Google account.
    Returns (username, role) on success, raises on error.
    """
    # Build a safe username from email prefix (not display name, which may have spaces)
    base = re.sub(r'[^\w]', '_', email.split('@')[0].lower())[:20]
    existing_by_email = None
    for uname, info in auth_manager.get_all_users():
        if info.get('google_email') == email:
            existing_by_email = (uname, info.get('role','user'), info.get('active', True))
            break

    if existing_by_email:
        uname, urole, active = existing_by_email
        if not active:
            raise RuntimeError("Your account has been disabled by the admin.")
        # Track login
        auth_manager._users[uname]['login_count'] = auth_manager._users[uname].get('login_count',0)+1
        auth_manager._users[uname]['last_login']   = time.strftime('%Y-%m-%d %H:%M:%S')
        auth_manager._save()
        return uname, urole
    else:
        # Auto-register new Google user
        username = base
        suffix = 1
        while auth_manager.exists(username):
            username = f"{base}_{suffix}"; suffix += 1
        # Random secure password (they'll never need it — Google auth only)
        import secrets as _sec
        pw = _sec.token_hex(16)
        auth_manager._users[username] = {
            'role':          role,
            'password':      auth_manager._hash(pw),
            'google_email':  email,
            'google_name':   name,
            'created':       time.strftime('%Y-%m-%d %H:%M:%S'),
            'login_count':   1,
            'last_login':    time.strftime('%Y-%m-%d %H:%M:%S'),
            'active':        True,
        }
        auth_manager._save()
        return username, role

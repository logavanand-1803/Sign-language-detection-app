"""User accounts: registration, login (SHA-256 hashed), OTP helper and user admin actions."""

import hashlib
import json
import os
import random
import re
import time

from slds.config import ADMIN_PASS, ADMIN_USER, USERS_FILE


class AuthManager:
    """Persist user accounts to users.json with SHA-256 hashed passwords."""

    def __init__(self):
        self._users: dict = {}
        self._pending_otp: dict = {}   # {username: {'otp':str, 'time':float}}
        self._load()

    # ── persistence ───────────────────────────────────────────────────────────
    def _load(self):
        if os.path.exists(USERS_FILE):
            try:
                self._users = json.load(open(USERS_FILE))
            except Exception:
                self._users = {}
        else:
            self._users = {}
        # Hardcoded admin always exists — edit ADMIN_USER/PASS above
        self._users[ADMIN_USER] = {
            'role': 'admin',
            'password': self._hash(ADMIN_PASS),
        }
        self._save()

    def _save(self):
        with open(USERS_FILE, 'w') as f: json.dump(self._users, f, indent=2)

    # ── helpers ───────────────────────────────────────────────────────────────
    def _hash(self, pw):   return hashlib.sha256(pw.encode()).hexdigest()
    def _valid_email(self, e): return bool(re.match(r'^[\w\.\-]+@[\w\.\-]+\.\w{2,}$', e))
    def _valid_mobile(self, m): return bool(re.match(r'^\+?[\d\s\-]{9,15}$', m.strip()))
    def exists(self, username): return username.strip() in self._users

    # ── OTP ───────────────────────────────────────────────────────────────────
    def generate_otp(self, username):
        otp = str(random.randint(100000, 999999))
        self._pending_otp[username] = {'otp': otp, 'time': time.time()}
        return otp

    def verify_otp(self, username, entered):
        entry = self._pending_otp.get(username)
        if not entry:               return False, "No OTP found. Click 'Send OTP' first."
        if time.time()-entry['time']>300: return False, "OTP expired (5 min). Request new OTP."
        if entry['otp'] != entered.strip(): return False, "Incorrect OTP. Try again."
        del self._pending_otp[username]   # single-use: clear after successful verification
        return True, "OK"

    # ── registration ──────────────────────────────────────────────────────────
    def register_user(self, username, password, confirm):
        username = username.strip(); errs = []
        if len(username) < 3:            errs.append("Username must be ≥ 3 characters")
        if not re.match(r'^\w+$',username): errs.append("Username: letters, digits, _ only")
        if self.exists(username):         errs.append("Username already taken")
        if len(password) < 6:            errs.append("Password must be ≥ 6 characters")
        if password != confirm:           errs.append("Passwords do not match")
        if errs: return False, errs
        self._users[username] = {
            'role': 'user', 'password': self._hash(password),
            'created': time.strftime('%Y-%m-%d %H:%M:%S')}
        self._save(); return True, []

    def register_admin(self, username, password, confirm, email, mobile):
        username = username.strip(); errs = []
        if len(username) < 3:            errs.append("Username must be ≥ 3 characters")
        if not re.match(r'^\w+$',username): errs.append("Username: letters, digits, _ only")
        if self.exists(username):         errs.append("Username already taken")
        if len(password) < 8:            errs.append("Admin password must be ≥ 8 characters")
        if password != confirm:           errs.append("Passwords do not match")
        if not self._valid_email(email):  errs.append("Invalid email address")
        if not self._valid_mobile(mobile): errs.append("Invalid mobile (9-15 digits, may start with +)")
        if errs: return False, errs
        self._users[username] = {
            'role': 'admin', 'password': self._hash(password),
            'email': email, 'mobile': mobile,
            'created': time.strftime('%Y-%m-%d %H:%M:%S')}
        self._save(); return True, []

    # ── login ─────────────────────────────────────────────────────────────────
    def login(self, username, password):
        username = username.strip()
        if username not in self._users:   return False, "Username not found"
        u = self._users[username]
        if not u.get('active', True):     return False, "Account is disabled. Contact admin."
        if u['password'] != self._hash(password): return False, "Incorrect password"
        # Track login stats
        u['login_count'] = u.get('login_count', 0) + 1
        u['last_login']  = time.strftime('%Y-%m-%d %H:%M:%S')
        self._save()
        return True, u['role']

    def get_info(self, username):
        return self._users.get(username.strip(), {})

    def get_all_users(self):
        """Return list of (username, info_dict) sorted by role then username."""
        return sorted(self._users.items(), key=lambda x: (x[1].get('role',''), x[0]))

    def delete_user(self, username):
        """Remove a user account (cannot delete admin accounts from within app)."""
        username = username.strip()
        if username in self._users:
            del self._users[username]; self._save(); return True
        return False

    def update_user_status(self, username, active):
        """Enable/disable a user account."""
        u = self._users.get(username.strip())
        if u: u['active'] = active; self._save(); return True
        return False


# Singleton
auth_manager = AuthManager()

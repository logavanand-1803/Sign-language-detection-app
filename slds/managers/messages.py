"""Admin->user inbox messages and user->admin reports, saved to messages.json."""

import json
import os
import time

from slds.config import MESSAGES_FILE
from slds.managers.auth import auth_manager


class MessagesManager:
    """
    messages.json structure:
    {
      "inbox":   [ {id, from, to, subject, body, timestamp, read, type} ],
      "reports": [ {id, from_user, subject, body, timestamp, read_by_admin, category, reply} ]
    }
    """
    def __init__(self):
        self._data = {"inbox": [], "reports": []}
        self._load()

    def _load(self):
        if os.path.exists(MESSAGES_FILE):
            try: self._data = json.load(open(MESSAGES_FILE)); return
            except Exception: pass
        self._save()

    def _save(self):
        with open(MESSAGES_FILE, 'w') as f: json.dump(self._data, f, indent=2)

    def _uid(self):
        import uuid; return str(uuid.uuid4())[:8]

    # ── Admin → User (broadcast or direct) ───────────────────────────────────
    def send_admin_message(self, from_admin, to_user, subject, body, msg_type="announcement"):
        """Send a message from admin to one user (or 'ALL' for broadcast)."""
        if to_user == "ALL":
            users = [u for u,d in auth_manager.get_all_users() if d.get('role')=='user']
        else:
            users = [to_user]
        ts = time.strftime('%Y-%m-%d %H:%M')
        for u in users:
            self._data["inbox"].append({
                "id":        self._uid(),
                "from":      from_admin,
                "to":        u,
                "subject":   subject,
                "body":      body,
                "timestamp": ts,
                "read":      False,
                "type":      msg_type,
            })
        self._save()
        return len(users)

    def get_inbox(self, username):
        """Messages for this user, newest first."""
        return sorted(
            [m for m in self._data["inbox"] if m["to"] == username],
            key=lambda x: x["timestamp"], reverse=True)

    def mark_read(self, msg_id):
        for m in self._data["inbox"]:
            if m["id"] == msg_id: m["read"] = True; break
        self._save()

    def unread_count(self, username):
        return sum(1 for m in self._data["inbox"]
                   if m["to"] == username and not m["read"])

    def delete_message(self, msg_id, username):
        self._data["inbox"] = [m for m in self._data["inbox"]
                                if not (m["id"]==msg_id and m["to"]==username)]
        self._save()

    # ── User → Admin (report / suggestion / feedback) ────────────────────────
    def send_report(self, from_user, subject, body, category="suggestion"):
        ts = time.strftime('%Y-%m-%d %H:%M')
        self._data["reports"].append({
            "id":             self._uid(),
            "from_user":      from_user,
            "subject":        subject,
            "body":           body,
            "timestamp":      ts,
            "read_by_admin":  False,
            "category":       category,
            "reply":          "",
        })
        self._save()

    def get_reports(self):
        """All reports, newest first."""
        return sorted(self._data["reports"], key=lambda x: x["timestamp"], reverse=True)

    def unread_reports_count(self):
        return sum(1 for r in self._data["reports"] if not r["read_by_admin"])

    def mark_report_read(self, rep_id):
        for r in self._data["reports"]:
            if r["id"] == rep_id: r["read_by_admin"] = True; break
        self._save()

    def reply_report(self, rep_id, reply_text):
        for r in self._data["reports"]:
            if r["id"] == rep_id: r["reply"] = reply_text; r["read_by_admin"] = True; break
        self._save()

    def delete_report(self, rep_id):
        self._data["reports"] = [r for r in self._data["reports"] if r["id"] != rep_id]
        self._save()

    def get_all_inbox(self):
        """Admin view: all messages sent, newest first."""
        return sorted(self._data["inbox"], key=lambda x: x["timestamp"], reverse=True)


messages_manager = MessagesManager()

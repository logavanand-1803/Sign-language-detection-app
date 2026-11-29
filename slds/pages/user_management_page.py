"""User Management page (admin): list, enable/disable and delete users."""

import time

import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

from slds.config import (
    ACCENT,
    ACCENT2,
    BG,
    BORDER,
    CARD,
    PANEL,
    SUBTEXT,
    SUCCESS,
    TEXT,
    WARNING,
)
from slds.managers.auth import auth_manager
from slds.pages.base import Base


class UserManagementPage(Base):
    """
    Admin dashboard — user analytics and management.
    Shows: user ID, username, role, email/mobile, login count,
           last login, account status. Admin can disable or delete users.
    """

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._build()

    def _build(self):
        self._hdr("👥  User Management",
                  "View all registered users, login stats, and manage account access.")

        body = tk.Frame(self, bg=BG, padx=24, pady=8)
        body.pack(fill="both", expand=True)

        # ── Top stats row ─────────────────────────────────────────────────────
        stats_row = tk.Frame(body, bg=BG); stats_row.pack(fill="x", pady=(0,12))
        self._stat_cards = {}
        for key, label, color in [
            ("total",  "Total Users",    ACCENT),
            ("users",  "User Accounts",  SUCCESS),
            ("admins", "Admin Accounts", ACCENT2),
            ("today",  "Logins Today",   WARNING),
        ]:
            sc = self._card(stats_row); sc.pack(side="left", padx=(0,10))
            tk.Label(sc, text=f"  {label}", font=self.app.f_badge,
                     bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
            si = tk.Frame(sc, bg=CARD, padx=16, pady=10, width=130); si.pack(); si.pack_propagate(False)
            val_lbl = tk.Label(si, text="—",
                                font=tkfont.Font(family="Segoe UI", size=22, weight="bold"),
                                bg=CARD, fg=color)
            val_lbl.pack()
            self._stat_cards[key] = val_lbl

        # Refresh button
        self._btn(stats_row, "🔄  Refresh", self._refresh,
                  color=BORDER, width=12).pack(side="right", padx=(10,0))
        self._btn(stats_row, "🔍  Search", lambda: None,
                  color=PANEL, width=10).pack(side="right")

        # ── Search bar ────────────────────────────────────────────────────────
        sf = tk.Frame(body, bg=BG); sf.pack(fill="x", pady=(0,8))
        tk.Label(sf, text="Search:", font=self.app.f_lbl, bg=BG, fg=SUBTEXT).pack(side="left", padx=(0,6))
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", lambda *a: self._refresh())
        se = tk.Entry(sf, textvariable=self._search_var, bg=PANEL, fg=TEXT,
                      font=self.app.f_body, relief="flat", insertbackground=ACCENT, width=24)
        se.pack(side="left", ipady=4, padx=(0,10))
        # Role filter
        self._filter_var = tk.StringVar(value="all")
        for val, txt in [("all","All"),("user","Users"),("admin","Admins")]:
            tk.Radiobutton(sf, text=txt, variable=self._filter_var, value=val,
                           bg=BG, fg=TEXT, selectcolor=CARD, activebackground=BG,
                           font=self.app.f_lbl, command=self._refresh).pack(side="left", padx=4)

        # ── User table ────────────────────────────────────────────────────────
        tbl = self._card(body); tbl.pack(fill="both", expand=True)

        # Column header
        hdr = tk.Frame(tbl, bg=BORDER); hdr.pack(fill="x")
        for txt, w in [("ID",50),("Username",120),("Role",70),("Email / Mobile",180),
                        ("Login Count",90),("Last Login",140),("Created",110),("Status",70),("Actions",90)]:
            tk.Label(hdr, text=txt, font=self.app.f_badge, bg=BORDER, fg=SUBTEXT,
                     width=w//8, anchor="w", padx=4, pady=5).pack(side="left")

        # Scrollable rows
        scroll_outer, self._tbl_inner, _ = self._scrollable(tbl, bg=CARD, show_scroll_btns=False)
        scroll_outer.pack(fill="both", expand=True, padx=0, pady=0)

        self._refresh()

    def on_enter(self): self._refresh()

    def _refresh(self):
        # Update stat cards
        all_users = auth_manager.get_all_users()
        today = time.strftime('%Y-%m-%d')
        total  = len(all_users)
        users  = sum(1 for _,u in all_users if u.get('role')=='user')
        admins = sum(1 for _,u in all_users if u.get('role')=='admin')
        logins_today = sum(1 for _,u in all_users
                           if u.get('last_login','').startswith(today))
        self._stat_cards["total"].configure(text=str(total))
        self._stat_cards["users"].configure(text=str(users))
        self._stat_cards["admins"].configure(text=str(admins))
        self._stat_cards["today"].configure(text=str(logins_today))

        # Filter
        q       = self._search_var.get().lower().strip()
        role_f  = self._filter_var.get()
        rows = []
        for uid_num, (uname, info) in enumerate(all_users, start=1):
            if q and q not in uname.lower(): continue
            if role_f != "all" and info.get('role') != role_f: continue
            rows.append((uid_num, uname, info))

        # Clear and rebuild table
        for w in self._tbl_inner.winfo_children(): w.destroy()
        if not rows:
            tk.Label(self._tbl_inner, text="No users found.",
                     font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=20).pack()
            return

        for uid_num, uname, info in rows:
            self._user_row(uid_num, uname, info)

    def _user_row(self, uid_num, uname, info):
        role     = info.get('role', 'user')
        active   = info.get('active', True)
        count    = info.get('login_count', 0)
        last_in  = info.get('last_login',  '—')
        created  = info.get('created',     '—')[:10]
        email    = info.get('email',  info.get('mobile','—'))
        is_admin = (role == 'admin')
        row_bg   = CARD if uid_num % 2 == 0 else "#1A1D26"

        row = tk.Frame(self._tbl_inner, bg=row_bg, pady=4)
        row.pack(fill="x", padx=2)

        # ID
        tk.Label(row, text=f"  #{uid_num:04d}", font=self.app.f_mono,
                 bg=row_bg, fg=SUBTEXT, width=7, anchor="w").pack(side="left")
        # Username
        tk.Label(row, text=uname, font=self.app.f_body,
                 bg=row_bg, fg=TEXT if active else SUBTEXT, width=14, anchor="w").pack(side="left")
        # Role badge
        rc = ACCENT2 if is_admin else ACCENT
        rb_bg = f"rgba({rc},.1)" if False else (
            "#2a0f14" if is_admin else "#0a1e24")
        tk.Label(row, text=f" {'ADMIN' if is_admin else 'USER'} ",
                 font=self.app.f_badge, bg=rc, fg=BG,
                 padx=4, pady=1).pack(side="left", padx=(0,8))
        # Email / mobile
        tk.Label(row, text=email[:22], font=self.app.f_lbl,
                 bg=row_bg, fg=SUBTEXT, width=20, anchor="w").pack(side="left")
        # Login count with bar
        cnt_col = SUCCESS if count > 5 else (WARNING if count > 0 else SUBTEXT)
        tk.Label(row, text=str(count), font=self.app.f_body,
                 bg=row_bg, fg=cnt_col, width=7, anchor="center").pack(side="left")
        # Last login
        tk.Label(row, text=last_in[:16], font=self.app.f_lbl,
                 bg=row_bg, fg=SUBTEXT, width=16, anchor="w").pack(side="left")
        # Created
        tk.Label(row, text=created, font=self.app.f_lbl,
                 bg=row_bg, fg=SUBTEXT, width=11, anchor="w").pack(side="left")
        # Status chip
        st_col = SUCCESS if active else ACCENT2
        tk.Label(row, text="●  Active" if active else "●  Disabled",
                 font=self.app.f_lbl, bg=row_bg, fg=st_col,
                 width=9, anchor="w").pack(side="left")
        # Action buttons
        ac = tk.Frame(row, bg=row_bg); ac.pack(side="right", padx=6)
        if not is_admin:
            # Toggle active/disabled
            tog_txt = "Disable" if active else "Enable"
            tog_col = WARNING if active else SUCCESS
            tk.Button(ac, text=tog_txt, font=self.app.f_lbl, bg=tog_col,
                      fg=BG, relief="flat", cursor="hand2", padx=6,
                      command=lambda u=uname, a=active: self._toggle(u, a)
                      ).pack(side="left", padx=2)
            # Delete
            tk.Button(ac, text="Delete", font=self.app.f_lbl, bg=ACCENT2,
                      fg="#fff", relief="flat", cursor="hand2", padx=6,
                      command=lambda u=uname: self._delete_user(u)
                      ).pack(side="left", padx=2)

    def _toggle(self, uname, currently_active):
        new_state = not currently_active
        auth_manager.update_user_status(uname, new_state)
        self._refresh()

    def _delete_user(self, uname):
        if messagebox.askyesno("Delete User",
            f'Permanently delete account "{uname}"?\nThis cannot be undone.'):
            auth_manager.delete_user(uname)
            self._refresh()

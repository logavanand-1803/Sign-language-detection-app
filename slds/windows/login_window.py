"""Login screen shown on startup. Opens AdminApp or UserApp after a successful login."""

import tkinter as tk
from tkinter import font as tkfont

from slds.config import ACCENT, ACCENT2, BG, BORDER, CARD, PANEL, SUBTEXT, TEXT
from slds.managers.auth import auth_manager
from slds.windows.register_window import RegisterWindow


class LoginWindow(tk.Tk):
    """
    Role selector + login screen shown on startup.
    On successful login, destroys itself and opens AdminApp or UserApp.
    """

    def __init__(self):
        super().__init__()
        self.title("Sign Language Detector Studio  v3  —  Login")
        self.geometry("540x500"); self.resizable(False, False)
        self.configure(bg=BG)
        self._build()

    # ── fonts ─────────────────────────────────────────────────────────────────
    def _fonts(self):
        self.f_title = tkfont.Font(family="Segoe UI", size=20, weight="bold")
        self.f_head  = tkfont.Font(family="Segoe UI", size=12, weight="bold")
        self.f_body  = tkfont.Font(family="Segoe UI", size=10)
        self.f_lbl   = tkfont.Font(family="Segoe UI", size=9)

    def _build(self):
        self._fonts()
        # ── header ────────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=BG, pady=24); hdr.pack(fill="x")
        tk.Label(hdr, text="🤟", font=("Segoe UI Emoji", 40), bg=BG, fg=ACCENT).pack()
        tk.Label(hdr, text="Sign Language Detector Studio",
                 font=self.f_title, bg=BG, fg=TEXT).pack()
        tk.Label(hdr, text="v3  —  Sign Language Recognition",
                 font=self.f_lbl, bg=BG, fg=SUBTEXT).pack()
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=32)

        # ── form card ─────────────────────────────────────────────────────────
        card = tk.Frame(self, bg=CARD, highlightthickness=1,
                        highlightbackground=BORDER)
        card.pack(padx=48, pady=20, fill="x")
        fi = tk.Frame(card, bg=CARD, padx=28, pady=20); fi.pack(fill="x")

        tk.Label(fi, text="Username", font=self.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        self._user_entry = tk.Entry(fi, bg=PANEL, fg=TEXT, font=self.f_body,
                                    relief="flat", insertbackground=ACCENT)
        self._user_entry.pack(fill="x", pady=(2,10), ipady=6)

        tk.Label(fi, text="Password", font=self.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        pw_row = tk.Frame(fi, bg=CARD); pw_row.pack(fill="x", pady=(2,4))
        self._pw_entry = tk.Entry(pw_row, bg=PANEL, fg=TEXT, font=self.f_body,
                                   relief="flat", show="•", insertbackground=ACCENT)
        self._pw_entry.pack(side="left", fill="x", expand=True, ipady=6)
        tk.Button(pw_row, text="👁", bg=PANEL, fg=SUBTEXT, relief="flat",
                  cursor="hand2", font=self.f_lbl,
                  command=self._toggle_pw).pack(side="left", padx=(4,0), ipady=4)

        self._err_lbl = tk.Label(fi, text="", bg=CARD, fg=ACCENT2, font=self.f_lbl,
                                  wraplength=380, justify="left")
        self._err_lbl.pack(anchor="w", pady=(4,0))

        # ── buttons ───────────────────────────────────────────────────────────
        btn_row = tk.Frame(self, bg=BG, pady=12); btn_row.pack()
        tk.Button(btn_row, text="  LOGIN  ", font=self.f_head,
                  bg=ACCENT, fg=BG, relief="flat", cursor="hand2",
                  padx=30, pady=10, command=self._do_login).pack(side="left", padx=6)
        tk.Button(btn_row, text="Register New Account",
                  font=self.f_lbl, bg=BORDER, fg=TEXT, relief="flat",
                  cursor="hand2", padx=16, pady=10,
                  command=self._open_register).pack(side="left", padx=6)

        self._user_entry.bind("<Return>", lambda e: self._pw_entry.focus())
        self._pw_entry.bind("<Return>", lambda e: self._do_login())
        self._user_entry.focus()

        tk.Label(self, text="No account? Click 'Register New Account'.",
                 font=self.f_lbl, bg=BG, fg=SUBTEXT).pack(pady=(0,8))

    def _toggle_pw(self):
        cur = self._pw_entry.cget("show")
        self._pw_entry.configure(show="" if cur=="•" else "•")

    def _do_login(self):
        user = self._user_entry.get().strip()
        pw   = self._pw_entry.get()
        if not user or not pw:
            self._err_lbl.configure(text="Please enter username and password."); return
        ok, result = auth_manager.login(user, pw)
        if not ok:
            self._err_lbl.configure(text="⚠  " + result); return
        self._launch_app(user, result)   # result is the role string

    def _open_register(self):
        RegisterWindow(self, "user")    # always register as normal user

    def _launch_app(self, username, role):
        from slds.apps.admin_app import AdminApp   # imported here to avoid a circular import
        from slds.apps.user_app import UserApp
        info = auth_manager.get_info(username)
        self.destroy()          # destroy login window FIRST — only one tk.Tk allowed
        if role == "admin":
            AdminApp(username, info).mainloop()
        else:
            UserApp(username, info).mainloop()

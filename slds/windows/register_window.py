"""Registration dialog (user accounts; admin + OTP flow exists but is not reachable from the UI)."""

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


class RegisterWindow(tk.Toplevel):
    """
    User registration:  username + password + confirm (simple)
    Admin registration: + email + mobile + OTP verification step
    """

    def __init__(self, parent, role):
        super().__init__(parent)
        self._role = role
        self._otp_sent = False
        f_lbl  = tkfont.Font(family="Segoe UI", size=9)
        f_head = tkfont.Font(family="Segoe UI", size=12, weight="bold")
        f_body = tkfont.Font(family="Segoe UI", size=10)
        f_title= tkfont.Font(family="Segoe UI", size=14, weight="bold")
        self._f = (f_lbl, f_head, f_body, f_title)

        title_txt = "Register — Admin Account" if role=="admin" else "Register — User Account"
        self.title(title_txt)
        w = 540 if role=="admin" else 480
        h = 680 if role=="admin" else 480
        self.geometry(f"{w}x{h}"); self.resizable(False, False)
        self.configure(bg=BG); self.grab_set()
        self._build(f_lbl, f_head, f_body, f_title)

    def _field(self, parent, label, show="", f_lbl=None, f_body=None):
        tk.Label(parent, text=label, font=f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        e = tk.Entry(parent, bg=PANEL, fg=TEXT, font=f_body,
                     relief="flat", show=show, insertbackground=ACCENT)
        e.pack(fill="x", pady=(2,10), ipady=6)
        return e

    def _build(self, f_lbl, f_head, f_body, f_title):
        # header
        hdr = tk.Frame(self, bg=BG, pady=16); hdr.pack(fill="x")
        icon = "🔧" if self._role=="admin" else "👤"
        tk.Label(hdr, text=f"{icon}  New Account", font=f_title, bg=BG, fg=TEXT).pack()
        col = ACCENT2 if self._role=="admin" else ACCENT
        tag = "Admin — requires email + mobile verification" if self._role=="admin" else "User — learning + live detection"
        tk.Label(hdr, text=tag, font=f_lbl, bg=BG, fg=col).pack()
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=24)

        card = tk.Frame(self, bg=CARD, highlightthickness=1,
                        highlightbackground=BORDER)
        card.pack(padx=32, pady=12, fill="x")
        fi = tk.Frame(card, bg=CARD, padx=24, pady=16); fi.pack(fill="x")

        self._u  = self._field(fi, "Username  (letters, digits, _)", f_lbl=f_lbl, f_body=f_body)
        self._pw = self._field(fi, "Password  (min 8 chars for admin, 6 for user)",
                               show="•", f_lbl=f_lbl, f_body=f_body)
        self._c  = self._field(fi, "Confirm Password", show="•", f_lbl=f_lbl, f_body=f_body)

        if self._role == "admin":
            tk.Frame(fi, bg=BORDER, height=1).pack(fill="x", pady=(4,12))
            tk.Label(fi, text="Email Address", font=f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
            self._email = tk.Entry(fi, bg=PANEL, fg=TEXT, font=f_body,
                                   relief="flat", insertbackground=ACCENT)
            self._email.pack(fill="x", pady=(2,10), ipady=6)

            tk.Label(fi, text="Mobile Number  (e.g. +1 234 567 8900)",
                     font=f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
            self._mob = tk.Entry(fi, bg=PANEL, fg=TEXT, font=f_body,
                                 relief="flat", insertbackground=ACCENT)
            self._mob.pack(fill="x", pady=(2,10), ipady=6)

            otp_row = tk.Frame(fi, bg=CARD); otp_row.pack(fill="x", pady=(0,4))
            tk.Label(otp_row, text="Verification OTP", font=f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
            otp_inner = tk.Frame(otp_row, bg=CARD); otp_inner.pack(fill="x", pady=(2,0))
            self._otp_entry = tk.Entry(otp_inner, bg=PANEL, fg=TEXT, font=f_body,
                                       relief="flat", insertbackground=ACCENT, width=14)
            self._otp_entry.pack(side="left", ipady=6)
            self._otp_btn = tk.Button(
                otp_inner, text="Send OTP",
                font=f_lbl, bg=WARNING, fg=BG, relief="flat", cursor="hand2",
                padx=12, pady=6, command=self._send_otp)
            self._otp_btn.pack(side="left", padx=(8,0))
            self._otp_info = tk.Label(fi, text="", font=f_lbl, bg=CARD, fg=SUCCESS,
                                       wraplength=440, justify="left")
            self._otp_info.pack(anchor="w")

        self._err = tk.Label(fi, text="", bg=CARD, fg=ACCENT2, font=f_lbl,
                              wraplength=460, justify="left")
        self._err.pack(anchor="w", pady=(4,0))

        btn_row = tk.Frame(self, bg=BG, pady=12); btn_row.pack()
        reg_lbl = "Verify OTP & Register" if self._role=="admin" else "Register"
        tk.Button(btn_row, text=f"  {reg_lbl}  ",
                  font=f_head, bg=ACCENT2 if self._role=="admin" else ACCENT,
                  fg=BG, relief="flat", cursor="hand2", padx=24, pady=10,
                  command=self._do_register).pack(side="left", padx=8)
        tk.Button(btn_row, text="Cancel", font=f_lbl, bg=BORDER, fg=TEXT,
                  relief="flat", cursor="hand2", padx=16, pady=10,
                  command=self.destroy).pack(side="left", padx=4)

    def _send_otp(self):
        """Generate OTP and show it in a dialog (simulate sending to email/mobile)."""
        email = self._email.get().strip()
        mob   = self._mob.get().strip()
        uname = self._u.get().strip()
        if not uname:
            self._err.configure(text="⚠  Enter a username first."); return
        if not auth_manager._valid_email(email):
            self._err.configure(text="⚠  Enter a valid email first."); return
        if not auth_manager._valid_mobile(mob):
            self._err.configure(text="⚠  Enter a valid mobile number first."); return
        otp = auth_manager.generate_otp(uname)
        self._otp_sent = True
        self._err.configure(text="")
        self._otp_info.configure(
            text=f"✓ OTP sent (simulated).\n"
                 f"In production this would be delivered to:\n"
                 f"  Email: {email}\n  Mobile: {mob}", fg=SUCCESS)
        messagebox.showinfo(
            "OTP Verification (Simulated)",
            f"Your OTP has been sent to:\n"
            f"  📧 Email:  {email}\n"
            f"  📱 Mobile: {mob}\n\n"
            f"─────────────────────────────\n"
            f"  OTP Code: {otp}\n"
            f"─────────────────────────────\n\n"
            f"(In production this dialog would not appear — "
            f"the OTP would arrive via email/SMS.)",
            parent=self)

    def _do_register(self):
        u = self._u.get(); pw = self._pw.get(); c = self._c.get()
        if self._role == "user":
            ok, errs = auth_manager.register_user(u, pw, c)
            if not ok:
                self._err.configure(text="⚠  " + "\n".join(errs)); return
            messagebox.showinfo("Registered", "User account created!\nYou can now log in.", parent=self)
            self.destroy()
        else:
            email = self._email.get().strip()
            mob   = self._mob.get().strip()
            otp   = self._otp_entry.get()
            if not self._otp_sent:
                self._err.configure(text="⚠  Click 'Send OTP' first to verify your identity."); return
            otp_ok, otp_msg = auth_manager.verify_otp(u.strip(), otp)
            if not otp_ok:
                self._err.configure(text="⚠  " + otp_msg); return
            ok, errs = auth_manager.register_admin(u, pw, c, email, mob)
            if not ok:
                self._err.configure(text="⚠  " + "\n".join(errs)); return
            messagebox.showinfo("Admin Registered",
                "Admin account created successfully!\nYou can now log in.", parent=self)
            self.destroy()

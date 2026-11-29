"""User main window: Learning, Live Detection, Inbox, Settings."""

import queue
import threading
import time

import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

from slds.config import ACCENT, ACCENT2, BG, BORDER, CARD, PANEL, SUBTEXT, SUCCESS, TEXT
from slds.lazy import cv2, load_cv2
from slds.managers.classes import ClassManager
from slds.managers.messages import messages_manager
from slds.pages.detect_page import DetectPage
from slds.pages.inbox_page import UserInboxPage
from slds.pages.learning_page import LearningPage
from slds.pages.settings_page import SettingsPage


class UserApp(tk.Tk):
    """Limited app for registered users: Learning Module + Live Detection."""

    def __init__(self, username, user_info):
        super().__init__()
        self.title(f"Sign Language Detector  v3  —  {username}")
        self.geometry("1400x880"); self.minsize(1000,680); self.configure(bg=BG)
        self.username     = username
        self.classes      = ClassManager()
        self.camera_index = tk.IntVar(value=0)
        self.dataset_size = tk.IntVar(value=100)
        self.n_estimators = tk.IntVar(value=100)
        self.active_page  = None
        self.cap          = None
        self.cam_running  = False
        self.log_queue    = queue.Queue()   # unused but required by DetectPage
        self._fonts(); self._layout()
        self.after(200, self._finish_init)

    def _fonts(self):
        self.f_title = tkfont.Font(family="Segoe UI", size=18, weight="bold")
        self.f_head  = tkfont.Font(family="Segoe UI", size=12, weight="bold")
        self.f_body  = tkfont.Font(family="Segoe UI", size=10)
        self.f_mono  = tkfont.Font(family="Consolas",  size=9)
        self.f_lbl   = tkfont.Font(family="Segoe UI", size=9)
        self.f_badge = tkfont.Font(family="Segoe UI", size=8, weight="bold")

    def _finish_init(self): self.show_page("learning")

    def _layout(self):
        sb = tk.Frame(self, bg=PANEL, width=185); sb.pack(side="left", fill="y"); sb.pack_propagate(False)
        lf = tk.Frame(sb, bg=PANEL, pady=20); lf.pack(fill="x")
        tk.Label(lf, text="🤟", font=("Segoe UI Emoji",30), bg=PANEL, fg=ACCENT).pack()
        tk.Label(lf, text="Sign Language", font=self.f_head, bg=PANEL, fg=TEXT).pack()
        tk.Label(lf, text="Detector  v3", font=self.f_lbl, bg=PANEL, fg=SUBTEXT).pack()
        tk.Label(lf, text=f"👤 {self.username}", font=self.f_lbl, bg=PANEL, fg=ACCENT).pack(pady=(4,0))
        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x", padx=14)

        self.nav_btns = {}
        nf = tk.Frame(sb, bg=PANEL, pady=10); nf.pack(fill="x")
        for key, num, lbl, col in [
            ("learning","🎓","Learning",      ACCENT),
            ("detect",  "🎯","Live Detection", SUCCESS),
            ("inbox",   "📬","Inbox",          "#FFD740"),
            ("settings","⚙","Settings",        "#A78BFA"),
        ]:
            f = tk.Frame(nf, bg=PANEL, cursor="hand2"); f.pack(fill="x", padx=8, pady=2)
            b = tk.Label(f, text=num, font=self.f_badge, bg=BORDER, fg=SUBTEXT, width=2, pady=3)
            b.pack(side="left", padx=(8,6), pady=5)
            tk.Label(f, text=lbl, font=self.f_body, bg=PANEL, fg=SUBTEXT, anchor="w").pack(side="left")
            # Unread badge for inbox
            if key == "inbox":
                self._inbox_badge = tk.Label(f, text="", font=self.f_badge,
                                              bg=ACCENT2, fg="#fff", padx=4, pady=1)
                # (packed dynamically when unread count > 0)
            f._badge=b; f._col=col
            for w in [f]+f.winfo_children():
                w.bind("<Button-1>", lambda e,k=key: self.show_page(k))
            self.nav_btns[key]=f

        # Info card
        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x", padx=14, pady=8)
        ic = tk.Frame(sb, bg=PANEL, padx=12, pady=8); ic.pack(fill="x")
        tk.Label(ic, text="Your access:", font=self.f_lbl, bg=PANEL, fg=SUBTEXT).pack(anchor="w")
        tk.Label(ic, text="✓ Learning Module\n✓ Live Detection\n✗ Admin Studio",
                 font=self.f_lbl, bg=PANEL, fg=TEXT, justify="left").pack(anchor="w")

        # Logout
        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x", padx=14, pady=4)
        tk.Button(sb, text="⬅ Logout", bg=BORDER, fg=ACCENT2, font=self.f_lbl,
                  relief="flat", cursor="hand2", command=self._logout).pack(fill="x", padx=14, pady=4)

        # Camera selector
        tk.Frame(sb, bg=BORDER, height=1).pack(fill="x", padx=14, side="bottom", pady=6)
        cf = tk.Frame(sb, bg=PANEL, pady=8); cf.pack(side="bottom", fill="x", padx=12)
        tk.Label(cf, text="Camera Index", font=self.f_lbl, bg=PANEL, fg=SUBTEXT).pack(anchor="w")
        cr = tk.Frame(cf, bg=PANEL); cr.pack(fill="x")
        for i in range(4):
            tk.Radiobutton(cr, text=str(i), variable=self.camera_index, value=i,
                           bg=PANEL, fg=TEXT, selectcolor=CARD, activebackground=PANEL,
                           font=self.f_lbl, command=self._change_cam).pack(side="left", padx=3)

        # Status bar
        sf = tk.Frame(self, bg=PANEL, height=30); sf.pack(side="bottom", fill="x"); sf.pack_propagate(False)
        self.status_lbl = tk.Label(sf, text="Ready", bg=PANEL, fg=SUCCESS, font=self.f_lbl, padx=12)
        self.status_lbl.pack(side="left", pady=4)
        tk.Frame(sf, bg=BORDER, width=1).pack(side="left", fill="y", pady=4)
        self.model_lbl = tk.Label(sf, text="", bg=PANEL, fg=SUBTEXT, font=self.f_lbl, padx=12)
        self.model_lbl.pack(side="left", pady=4)
        self.after(200, self._refresh_model_status)

        self.main = tk.Frame(self, bg=BG); self.main.pack(side="left", fill="both", expand=True)
        self.pages = {
            "learning": LearningPage(self.main, self),
            "detect":   DetectPage(self.main, self),
            "inbox":    UserInboxPage(self.main, self),
            "settings": SettingsPage(self.main, self),
        }
        # Poll for unread messages every 30 s
        self.after(5000, self._poll_unread)

    def _logout(self):
        if messagebox.askyesno("Logout", "Return to login screen?"):
            self.cam_running = False
            if self.cap:
                try: self.cap.release()
                except Exception: pass
            self.destroy()
            from slds.windows.login_window import LoginWindow   # avoid circular import
            LoginWindow().mainloop()

    def _poll_unread(self):
        """Check for new unread messages every 30 s and update inbox badge."""
        try:
            n = messages_manager.unread_count(self.username)
            badge = self._inbox_badge
            if n > 0:
                badge.configure(text=f" {n} ")
                badge.pack(side="right", padx=4)
            else:
                badge.pack_forget()
        except Exception: pass
        self.after(30000, self._poll_unread)

    def show_page(self, key):
        if self.active_page==key: return
        if self.active_page=="detect":
            threading.Thread(target=self.stop_camera, daemon=True).start()
        self.active_page=key
        for k,b in self.nav_btns.items():
            on=(k==key); b.configure(bg=CARD if on else PANEL)
            for w in b.winfo_children():
                # Skip _inbox_badge — it has its own background color (ACCENT2 red)
                if w is getattr(self, '_inbox_badge', None): continue
                w.configure(bg=CARD if on else PANEL)
            b._badge.configure(bg=b._col if on else BORDER, fg=BG if on else SUBTEXT)
        for k,p in self.pages.items(): p.pack_forget()
        self.pages[key].pack(fill="both", expand=True)
        self.pages[key].on_enter()

    def open_camera(self):
        if self.cap and self.cap.isOpened(): return True
        load_cv2()
        idx = self.camera_index.get()
        # CAP_DSHOW required on Windows — without it camera silently fails
        self.cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            # Fallback: try without CAP_DSHOW
            self.cap = cv2.VideoCapture(idx)
        if not self.cap.isOpened():
            self.after(0, lambda: messagebox.showerror("Camera Error",
                f"Cannot open camera {idx}.\nTry a different index."))
            self.cap = None; return False
        try: self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception: pass
        self.cam_running = True; return True

    def stop_camera(self):
        """Signal loops to stop. Loops release cap in their own thread."""
        self.cam_running = False
        deadline = time.time() + 1.0
        while self.cap is not None and time.time() < deadline:
            time.sleep(0.05)
        if self.cap:
            try: self.cap.release()
            except Exception: pass
            self.cap = None

    def _change_cam(self):
        if self.active_page=="detect":
            threading.Thread(target=self._restart_cam_bg, daemon=True).start()

    def _restart_cam_bg(self):
        self.stop_camera(); self.after(0, self.pages[self.active_page].on_enter)

    def _refresh_model_status(self):
        try:
            import mediapipe as _mp; ver=getattr(_mp,"__version__","installed")
            self.model_lbl.configure(text=f"mediapipe {ver}  ready", fg=SUCCESS)
        except ImportError:
            self.model_lbl.configure(text="mediapipe not installed", fg=ACCENT2)

    def log(self, msg, tag="info"): pass   # no console in user app

    def destroy(self):
        self.cam_running=False
        if self.cap:
            try: self.cap.release()
            except Exception: pass
        super().destroy()

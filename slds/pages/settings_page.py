"""Settings page (user): FPS preset, camera flip, confidence, skeleton overlay."""

import tkinter as tk

from slds.config import (
    ACCENT,
    ACCENT2,
    BG,
    BORDER,
    CARD,
    FPS_PRESETS,
    PURPLE,
    SUBTEXT,
    SUCCESS,
    TEXT,
    WARNING,
)
from slds.managers.auth import auth_manager
from slds.managers.settings import settings_manager
from slds.pages.base import Base


class SettingsPage(Base):
    """
    Per-user detection settings.
    FPS preset selection to prevent lag/freeze on low-end PCs.
    """

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._build()

    def _build(self):
        self._hdr("⚙  Settings",
                  "Customise live detection performance for your PC. Changes apply immediately.")

        body = tk.Frame(self, bg=BG, padx=32, pady=12); body.pack(fill="both", expand=True)

        # ── FPS Card ──────────────────────────────────────────────────────────
        fps_card = self._card(body); fps_card.pack(fill="x", pady=(0,14))
        tk.Label(fps_card, text="  🎞  Detection FPS — Choose based on your PC speed",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        fps_inner = tk.Frame(fps_card, bg=CARD, padx=20, pady=16); fps_inner.pack(fill="x")

        tk.Label(fps_inner,
                 text="Lower FPS = less lag & freeze on weak PCs\n"
                      "Higher FPS = smoother video but requires faster CPU/GPU",
                 font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w", pady=(0,12))

        self._fps_var = tk.StringVar(value=settings_manager.get_fps_label(self.app.username))

        for label, (fps, sleep, tick) in FPS_PRESETS.items():
            row = tk.Frame(fps_inner, bg=CARD, cursor="hand2"); row.pack(fill="x", pady=3)
            rb = tk.Radiobutton(row, variable=self._fps_var, value=label,
                                bg=CARD, activebackground=CARD,
                                selectcolor=ACCENT, cursor="hand2",
                                command=self._save_fps)
            rb.pack(side="left")
            # Color-coded labels
            if fps <= 5:    color = ACCENT2
            elif fps <= 10: color = WARNING
            elif fps <= 15: color = SUBTEXT
            elif fps <= 20: color = TEXT
            else:            color = SUCCESS
            tk.Label(row, text=label, font=self.app.f_body,
                     bg=CARD, fg=color, cursor="hand2",
                     ).pack(side="left", padx=(4,20))
            tk.Label(row, text=f"sleep={sleep:.3f}s  ui_tick={tick}ms",
                     font=self.app.f_mono if hasattr(self.app, 'f_mono') else self.app.f_lbl,
                     bg=CARD, fg=SUBTEXT).pack(side="left")
            row.bind("<Button-1>", lambda e, v=label: (self._fps_var.set(v), self._save_fps()))

        self._fps_status = tk.Label(fps_inner, text="", font=self.app.f_lbl, bg=CARD, fg=SUCCESS)
        self._fps_status.pack(anchor="w", pady=(8,0))

        # ── Camera Options Card ───────────────────────────────────────────────
        cam_card = self._card(body); cam_card.pack(fill="x", pady=(0,14))
        tk.Label(cam_card, text="  📷  Camera Options",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        cam_inner = tk.Frame(cam_card, bg=CARD, padx=20, pady=14); cam_inner.pack(fill="x")

        self._flip_var = tk.BooleanVar(value=settings_manager.get_flip(self.app.username))
        flip_row = tk.Frame(cam_inner, bg=CARD); flip_row.pack(fill="x", pady=(0,10))
        tk.Checkbutton(flip_row, text="  Mirror / Flip camera horizontally",
                       variable=self._flip_var, bg=CARD, fg=TEXT,
                       activebackground=CARD, selectcolor=ACCENT,
                       font=self.app.f_body, cursor="hand2",
                       command=self._save_cam).pack(side="left")

        # Skeleton toggle
        self._skel_var = tk.BooleanVar(value=settings_manager.get_skeleton(self.app.username))
        skel_row = tk.Frame(cam_inner, bg=CARD); skel_row.pack(fill="x", pady=(0,10))
        tk.Checkbutton(skel_row,
                       text="  Show hand landmark skeleton overlay on camera",
                       variable=self._skel_var, bg=CARD, fg=TEXT,
                       activebackground=CARD, selectcolor=ACCENT,
                       font=self.app.f_body, cursor="hand2",
                       command=self._save_cam).pack(side="left")

        # Word / Sentence builder toggle
        tk.Label(cam_inner, text="", bg=CARD, height=1).pack()   # spacer
        tk.Label(cam_inner, text="  🔤  Word / Sentence Builder",
                 font=self.app.f_badge, bg=CARD, fg=SUBTEXT, anchor="w").pack(fill="x")
        self._wb_var = tk.BooleanVar(value=settings_manager.get_word_builder(self.app.username))
        wb_row = tk.Frame(cam_inner, bg=CARD); wb_row.pack(fill="x", pady=(4,0))
        tk.Checkbutton(wb_row, text="  Enable word / sentence builder in Detection",
                       variable=self._wb_var, bg=CARD, fg=TEXT,
                       activebackground=CARD, selectcolor=PURPLE,
                       font=self.app.f_body, cursor="hand2",
                       command=self._save_cam).pack(side="left")

        # Hold-frames slider
        hold_row = tk.Frame(cam_inner, bg=CARD); hold_row.pack(fill="x", pady=(8,0))
        tk.Label(hold_row, text="Sign hold frames to confirm letter:",
                 font=self.app.f_body, bg=CARD, fg=TEXT).pack(side="left")
        self._hold_var = tk.IntVar(value=settings_manager.get_word_hold_frames(self.app.username))
        self._hold_lbl = tk.Label(hold_row, text=f"  {self._hold_var.get()}",
                                   font=self.app.f_body, bg=CARD, fg=PURPLE, width=4)
        self._hold_lbl.pack(side="right")
        tk.Scale(cam_inner, from_=3, to=30, resolution=1, orient="horizontal",
                 variable=self._hold_var, bg=CARD, fg=TEXT, troughcolor=BORDER,
                 highlightthickness=0, sliderlength=18,
                 command=self._on_hold_change).pack(fill="x", pady=(4,0))
        tk.Label(cam_inner, text="  Low = faster (less stable)   High = slower (more accurate)",
                 font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w", pady=(2,0))

        # Confidence
        conf_row = tk.Frame(cam_inner, bg=CARD); conf_row.pack(fill="x")
        tk.Label(conf_row, text="Detection Confidence Threshold:",
                 font=self.app.f_body, bg=CARD, fg=TEXT).pack(side="left")
        self._conf_var = tk.DoubleVar(value=settings_manager.get_confidence(self.app.username))
        self._conf_lbl = tk.Label(conf_row,
                                   text=f"  {self._conf_var.get():.2f}",
                                   font=self.app.f_body, bg=CARD, fg=ACCENT, width=6)
        self._conf_lbl.pack(side="right")
        sl = tk.Scale(cam_inner, from_=0.1, to=0.95, resolution=0.05,
                      orient="horizontal", variable=self._conf_var,
                      bg=CARD, fg=TEXT, troughcolor=BORDER,
                      highlightthickness=0, sliderlength=20,
                      command=self._on_conf_change)
        sl.pack(fill="x", pady=(6,0))

        self._cam_status = tk.Label(cam_inner, text="", font=self.app.f_lbl, bg=CARD, fg=SUCCESS)
        self._cam_status.pack(anchor="w", pady=(6,0))

        # ── Info Card ─────────────────────────────────────────────────────────
        info_card = self._card(body); info_card.pack(fill="x")
        tk.Label(info_card, text="  ℹ  PC Recommendation Guide",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        tk.Label(info_card,
                 text=(
                     "  • Lag / freeze during detection?  → Choose 'Very Low' or 'Low' preset\n"
                     "  • Camera freezes but audio is ok? → Reduce confidence threshold\n"
                     "  • Good PC but want smoothness?    → Choose 'High' or 'Max'\n"
                     "  • Flip is useful for selfie-mode webcams (image is mirrored)"
                 ),
                 font=self.app.f_lbl, bg=CARD, fg=TEXT,
                 justify="left", padx=14, pady=10).pack(anchor="w")

        # ── Account Card ─────────────────────────────────────────────────────
        acc_card = self._card(body); acc_card.pack(fill="x", pady=(14,0))
        tk.Label(acc_card, text="  🔑  Account Information",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        self._acc_info_lbl = tk.Label(acc_card, text="",
                 font=self.app.f_lbl, bg=CARD, fg=TEXT,
                 justify="left", padx=14, pady=10, anchor="w")
        self._acc_info_lbl.pack(anchor="w", fill="x")

    def on_enter(self):
        self._fps_var.set(settings_manager.get_fps_label(self.app.username))
        self._flip_var.set(settings_manager.get_flip(self.app.username))
        self._skel_var.set(settings_manager.get_skeleton(self.app.username))
        self._wb_var.set(settings_manager.get_word_builder(self.app.username))
        self._hold_var.set(settings_manager.get_word_hold_frames(self.app.username))
        self._conf_var.set(settings_manager.get_confidence(self.app.username))
        # Refresh account info (login_count updates every session)
        info = auth_manager.get_info(self.app.username)
        self._acc_info_lbl.configure(text=(
            f"  Username:    {self.app.username}\n"
            f"  Role:        {info.get('role','user')}\n"
            f"  Created:     {info.get('created','—')}\n"
            f"  Login count: {info.get('login_count',0)}\n"
            f"  Google:      {info.get('google_email','Not linked')}"
        ))

    def _save_fps(self):
        settings_manager.set(self.app.username, 'fps_label', self._fps_var.get())
        fps_val = FPS_PRESETS.get(self._fps_var.get(), (15,))[0]
        self._fps_status.configure(
            text=f"✓  Saved — {fps_val} FPS (takes effect on next detection start)")

    def _save_cam(self):
        settings_manager.set(self.app.username, 'flip_camera',        self._flip_var.get())
        settings_manager.set(self.app.username, 'show_skeleton',      self._skel_var.get())
        settings_manager.set(self.app.username, 'word_builder',       self._wb_var.get())
        self._cam_status.configure(text="✓  Camera / display settings saved")

    def _on_conf_change(self, val):
        v = float(val)
        self._conf_lbl.configure(text=f"  {v:.2f}")
        settings_manager.set(self.app.username, 'confidence', v)
        self._cam_status.configure(text=f"✓  Confidence set to {v:.2f}")

    def _on_hold_change(self, val):
        v = int(float(val))
        self._hold_lbl.configure(text=f"  {v}")
        settings_manager.set(self.app.username, 'word_hold_frames', v)
        self._cam_status.configure(text=f"✓  Hold frames set to {v}")

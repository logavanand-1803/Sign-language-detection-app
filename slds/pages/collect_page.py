"""Collect Images page (admin): capture training images from the webcam."""

import os
import threading
import time

import tkinter as tk
from tkinter import messagebox
from tkinter import ttk

from slds.config import (
    ACCENT,
    ACCENT2,
    BG,
    BORDER,
    CARD,
    DATA_DIR,
    PANEL,
    PURPLE,
    SUBTEXT,
    SUCCESS,
    TEXT,
    WARNING,
    class_data_dir,
)
from slds.lazy import ImageTk_mod, Image_mod, cv2
from slds.pages.base import Base


class CollectPage(Base):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._collecting = False; self._counter = 0; self._sevt = None
        self._build()
        self.app.classes.subscribe(self._refresh_sel)

    def _build(self):
        self._hdr("📷  Collect Images",
                  "Click 'Start Camera' first, then collect images for each class.")
        body = tk.Frame(self, bg=BG); body.pack(fill="both", expand=True, padx=28, pady=8)

        cc = self._card(body); cc.pack(side="left", fill="both", expand=True, padx=(0,12))
        self.cam = tk.Label(cc, bg="#000", text="⬅  Click 'Start Camera' to activate",
                            fg=SUBTEXT, font=self.app.f_body)
        self.cam.pack(fill="both", expand=True, padx=4, pady=4)
        self.status = tk.Label(cc, text="", bg=BORDER, fg=ACCENT, font=self.app.f_body, pady=4)
        self.status.pack(fill="x")

        ctrl = tk.Frame(body, bg=BG, width=220); ctrl.pack(side="left", fill="y"); ctrl.pack_propagate(False)

        self.cam_btn = self._btn(ctrl, "📷  Start Camera", self._start_camera, color=BORDER, width=26)
        self.cam_btn.configure(fg=TEXT); self.cam_btn.pack(fill="x", pady=(0,8))

        # Class selector with ▲▼ scroll
        sc = self._card(ctrl); sc.pack(fill="x", pady=(0,8))
        tk.Label(sc, text="  Select Class", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        sel_outer, self.sel, _ = self._scrollable(sc, bg=CARD, show_scroll_btns=False)
        sel_outer.pack(fill="x", padx=8, pady=4)
        # Fix height of the selector scroll area
        sc.configure(height=160); sel_outer.configure(height=140)
        self.sel_var = tk.IntVar(value=0)
        self._refresh_sel()

        st = self._card(ctrl); st.pack(fill="x", pady=(0,8))
        tk.Label(st, text="  Settings", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        si = tk.Frame(st, bg=CARD, padx=10, pady=8); si.pack(fill="x")
        tk.Label(si, text="Images per Class", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        tk.Spinbox(si, from_=10, to=1000, textvariable=self.app.dataset_size,
                   width=8, bg=PANEL, fg=TEXT, font=self.app.f_body, relief="flat",
                   insertbackground=ACCENT, buttonbackground=BORDER).pack(anchor="w", pady=2)

        self.b1 = self._btn(ctrl, "▶  Collect Selected",  self._one, width=26); self.b1.pack(fill="x", pady=4)
        self.b2 = self._btn(ctrl, "⚡  Collect ALL",       self._all, color=PURPLE, width=26); self.b2.pack(fill="x", pady=2)
        self.b3 = self._btn(ctrl, "⏹  Stop",              self._stop, color=ACCENT2, width=26); self.b3.pack(fill="x", pady=2)
        self.b3.configure(state="disabled")

        pc = self._card(ctrl); pc.pack(fill="x", pady=(8,0))
        tk.Label(pc, text="  Progress", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        pi = tk.Frame(pc, bg=CARD, padx=10, pady=8); pi.pack(fill="x")
        self.pc = tk.Label(pi, text="—", font=self.app.f_body, bg=CARD, fg=TEXT); self.pc.pack(anchor="w")
        self.pn = tk.Label(pi, text="", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT); self.pn.pack(anchor="w")
        self.pb = ttk.Progressbar(pi, length=200, mode="determinate"); self.pb.pack(fill="x", pady=4)

    def on_enter(self):
        self._refresh_sel()
        self.cam.configure(image="", text="⬅  Click 'Start Camera' to activate")
        self.status.configure(text="")

    def _refresh_sel(self):
        for w in self.sel.winfo_children(): w.destroy()
        for i, c in enumerate(self.app.classes.classes):
            cnt = self.app.classes.img_count(i)
            tk.Radiobutton(self.sel, variable=self.sel_var, value=i,
                           text=f"  {c['name']}", bg=CARD, fg=TEXT,
                           selectcolor=PANEL, activebackground=CARD,
                           font=self.app.f_body).pack(anchor="w")
            col = SUCCESS if cnt>=50 else (WARNING if cnt>0 else SUBTEXT)
            tk.Label(self.sel, text=f"    {cnt} images", font=self.app.f_lbl,
                     bg=CARD, fg=col).pack(anchor="w")

    def _start_camera(self):
        self.status.configure(text="Opening camera…", fg=WARNING)
        self.cam_btn.configure(state="disabled")
        threading.Thread(target=self._open_cam_bg, daemon=True).start()

    def _open_cam_bg(self):
        ok = self.app.open_camera()
        if ok:
            self.status.configure(text="Camera ready  ●", fg=SUCCESS)
            self.cam_btn.configure(text="🔄  Restart Camera", state="normal")
            threading.Thread(target=self._pvloop, daemon=True).start()
        else:
            self.status.configure(text="Camera failed — try another index", fg=ACCENT2)
            self.cam_btn.configure(state="normal")

    def _pvloop(self):
        self._pv_frame = None
        try:
            import mediapipe as _mp
            _pv_hands = _mp.solutions.hands.Hands(static_image_mode=False,
                max_num_hands=2, min_detection_confidence=0.5, min_tracking_confidence=0.5)
            _draw  = _mp.solutions.drawing_utils; _style = _mp.solutions.drawing_styles
            _CONN  = _mp.solutions.hands.HAND_CONNECTIONS
        except Exception: _pv_hands = None

        def _pv_tick():
            f2 = self._pv_frame
            if f2 is not None:
                self._pv_frame = None
                try:
                    img = Image_mod.fromarray(cv2.cvtColor(f2, cv2.COLOR_BGR2RGB))
                    tk_img = ImageTk_mod.PhotoImage(image=img)
                    self.cam.imgtk = tk_img; self.cam.configure(image=tk_img)
                except Exception: pass
            if self.app.cam_running: self.app.after(40, _pv_tick)

        self.app.after(40, _pv_tick)
        while self.app.cam_running:
            cap = self.app.cap          # local ref prevents race condition
            if not cap: break
            ret, f = cap.read()
            if not ret: time.sleep(0.01); continue
            f2 = cv2.resize(f, (640, 480))
            if _pv_hands is not None:
                try:
                    rgb = cv2.cvtColor(f2, cv2.COLOR_BGR2RGB); rgb.flags.writeable = False
                    res = _pv_hands.process(rgb); rgb.flags.writeable = True
                    if res.multi_hand_landmarks:
                        for hand_lm in res.multi_hand_landmarks:
                            _draw.draw_landmarks(f2, hand_lm, _CONN,
                                _style.get_default_hand_landmarks_style(),
                                _style.get_default_hand_connections_style())
                except Exception: pass
            if self._collecting and hasattr(self, '_cap_label'):
                cv2.putText(f2, f"{self._cap_label}  {self._cap_ctr}/{self._cap_total}",
                            (10,38), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,229,255), 2)
                cv2.rectangle(f2, (4,4), (636,476), (0,229,255), 2)
            self._last_frame = f; self._pv_frame = f2; time.sleep(0.04)
        if _pv_hands: _pv_hands.close()
        # Release cap in this thread — same thread that called cap.read()
        if self.app.cap:
            try: self.app.cap.release()
            except Exception: pass
            self.app.cap = None

    def _one(self): self._go([self.sel_var.get()])
    def _all(self): self._go(list(range(len(self.app.classes.classes))))

    def _go(self, ids):
        if not ids: return
        if not self.app.cam_running:
            messagebox.showinfo("Camera", "Please click 'Start Camera' first."); return
        self.b1.configure(state="disabled"); self.b2.configure(state="disabled")
        self.b3.configure(state="normal")
        threading.Thread(target=self._thread, args=(ids,), daemon=True).start()

    def _stop(self):
        self._collecting = False; self.app.cam_running = False
        if self._sevt: self._sevt.set()
        self.b1.configure(state="normal"); self.b2.configure(state="normal")
        self.b3.configure(state="disabled")
        self.cam_btn.configure(text="📷  Start Camera", state="normal")
        self.status.configure(text="Stopped", fg=WARNING)

    def _thread(self, ids):
        os.makedirs(DATA_DIR, exist_ok=True)
        n = self.app.dataset_size.get()
        EXTS = ('.jpg', '.jpeg', '.png', '.bmp', '.webp')
        for idx in ids:
            if not self.app.cam_running: break
            if idx >= len(self.app.classes.classes):
                continue
            cls = self.app.classes.classes[idx]; name = cls.get("name", f"class_{idx}")
            dest_dir = class_data_dir(name); os.makedirs(dest_dir, exist_ok=True)

            # Count existing images so new captures APPEND instead of overwrite
            existing = sum(1 for f in os.listdir(dest_dir)
                           if f.lower().endswith(EXTS))
            start_at = existing   # new files: existing+0, existing+1, ...

            self._collecting = False
            self.pc.configure(text=f"Class: {name}", fg=TEXT)
            if existing > 0:
                self.pn.configure(
                    text=f"Already {existing} images. Press SPACE to add more")
                self.status.configure(
                    text=f'"{name}" has {existing} imgs — press SPACE to ADD more', fg=WARNING)
            else:
                self.pn.configure(text="Press SPACE to start capturing")
                self.status.configure(
                    text=f'Show "{name}" sign — press SPACE', fg=WARNING)

            self._sevt = threading.Event()
            self.cam.focus_set()
            self.cam.bind("<space>", lambda e: self._sevt.set())
            self._sevt.wait()
            if not self.app.cam_running: break

            self._cap_label = name
            self._cap_total = start_at + n   # total will be existing + new
            self._cap_ctr   = start_at
            self._collecting = True
            self._counter    = 0             # counts new frames captured this session
            self.status.configure(text=f'Capturing "{name}"… (adding to {existing} existing)', fg=ACCENT)

            while self._counter < n and self.app.cam_running:
                f = getattr(self, '_last_frame', None)
                if f is None: time.sleep(0.02); continue
                # Save as start_at + counter so files never overwrite existing ones
                save_path = os.path.join(dest_dir, f"{start_at + self._counter}.jpg")
                cv2.imwrite(save_path, f)
                self._counter   += 1
                self._cap_ctr    = start_at + self._counter
                self.pb["value"] = int(self._counter / n * 100)
                self.pn.configure(text=f"{start_at + self._counter} / {start_at + n}  (+{self._counter} new)")
                self._last_frame = None
                time.sleep(0.05)   # ~20 fps capture

            self._collecting = False
            self.app.classes._notify()
            total_now = start_at + self._counter
            self.status.configure(
                text=f'✓ "{name}" — {self._counter} new images, {total_now} total', fg=SUCCESS)

        self.b1.configure(state="normal"); self.b2.configure(state="normal")
        self.b3.configure(state="disabled")
        self.status.configure(text="Collection complete!", fg=SUCCESS)
        self._refresh_sel()

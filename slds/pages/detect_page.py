"""Live Detection page (admin and user): real-time sign recognition from the webcam."""

import os
import pickle
import threading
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
    MODEL_FILE,
    PURPLE,
    SUBTEXT,
    SUCCESS,
    TEXT,
    WARNING,
)
from slds.lazy import ImageTk_mod, Image_mod, cv2, load_cv2
from slds.vision import (
    FEATURE_LEN,
    MP_FEAT_SIZE,
    draw_skeleton,
    extract_features,
    hand_bbox,
    make_detector,
    run_detector_full,
)
from slds.managers.settings import settings_manager
from slds.pages.base import Base


class DetectPage(Base):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._running = False; self._model = None
        self._flen = FEATURE_LEN; self._labels = {}
        self._erase_job = None   # after() id for 5-s auto-erase
        self._build()

    def _build(self):
        self._hdr("🎯  Live Detection", "Real-time recognition using your trained model.")
        body = tk.Frame(self, bg=BG); body.pack(fill="both", expand=True, padx=28, pady=8)

        # ── Left column: camera feed + prediction label ────────────────────────
        left = tk.Frame(body, bg=BG); left.pack(side="left", fill="both", expand=True, padx=(0,12))

        cc = self._card(left); cc.pack(fill="both", expand=True)
        self.cam = tk.Label(cc, bg="#000", text="Click '▶ Start Detection' to begin",
                            fg=SUBTEXT, font=self.app.f_body)
        self.cam.pack(fill="both", expand=True, padx=4, pady=4)

        # ── Prediction + hand indicator row ────────────────────────────────────
        pred_row = tk.Frame(cc, bg=CARD); pred_row.pack(fill="x")
        self.pred = tk.Label(pred_row, text="—", bg=CARD, fg=ACCENT,
                             font=tkfont.Font(family="Segoe UI", size=22, weight="bold"),
                             pady=6, padx=10)
        self.pred.pack(side="left", fill="x", expand=True)

        # Hand indicator badge (Right/Left/Both Hands)
        self.hand_lbl = tk.Label(pred_row, text="", bg=CARD, fg=SUBTEXT,
                                  font=self.app.f_badge, padx=10, pady=6)
        self.hand_lbl.pack(side="right")

        # ── Detected Sign Display — auto-shows sign, erases after 5 s ──────────
        wb_card = self._card(left); wb_card.pack(fill="x", pady=(8,0))
        hdr_row = tk.Frame(wb_card, bg=BORDER); hdr_row.pack(fill="x")
        tk.Label(hdr_row, text="  🔤  Detected Sign",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(side="left", fill="x", expand=True)
        self._wb_status_lbl = tk.Label(hdr_row, text="auto-clears in 5 s",
                                        font=self.app.f_lbl, bg=BORDER, fg=SUBTEXT, padx=6)
        self._wb_status_lbl.pack(side="right")

        wb_body = tk.Frame(wb_card, bg=CARD, padx=12, pady=12); wb_body.pack(fill="x")
        self._sentence_lbl = tk.Label(wb_body,
                                       text="Show your hand to detect a sign…",
                                       font=tkfont.Font(family="Segoe UI", size=16, weight="bold"),
                                       bg=CARD, fg=SUBTEXT, anchor="w",
                                       wraplength=430, justify="left")
        self._sentence_lbl.pack(fill="x")

        # ── Right column: controls + info + history ────────────────────────────
        ctrl = tk.Frame(body, bg=BG, width=210); ctrl.pack(side="left", fill="y"); ctrl.pack_propagate(False)

        mc = self._card(ctrl); mc.pack(fill="x", pady=(0,8))
        tk.Label(mc, text="  Model", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        mi = tk.Frame(mc, bg=CARD, padx=10, pady=8); mi.pack(fill="x")
        self.ml = tk.Label(mi, text="—", font=self.app.f_body, bg=CARD, fg=SUBTEXT); self.ml.pack(anchor="w")
        self.cl = tk.Label(mi, text="", font=self.app.f_lbl, bg=CARD, fg=TEXT, wraplength=215, justify="left")
        self.cl.pack(anchor="w", pady=(4,0))

        ck = self._card(ctrl); ck.pack(fill="x", pady=(0,8))
        tk.Label(ck, text="  How it works", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        tk.Label(ck, text=("  MediaPipe mp.solutions.hands\n  21 landmarks per hand\n  2 hands tracked\n  84 features per frame"),
                 font=self.app.f_lbl, bg=CARD, fg=SUCCESS, justify="left", padx=10, pady=8).pack(fill="x")
        self.mp_status_lbl = tk.Label(ck, text="", font=self.app.f_lbl, bg=CARD, fg=WARNING, justify="left", padx=10, pady=4)
        self.mp_status_lbl.pack(fill="x")

        self.sb = self._btn(ctrl, "▶  Start Detection", self._start, width=22); self.sb.pack(fill="x", pady=4)
        self.xb = self._btn(ctrl, "⏹  Stop", self._stop, color=ACCENT2, width=22); self.xb.pack(fill="x", pady=2)
        self.xb.configure(state="disabled")
        cb = self._btn(ctrl, "🗑  Clear History", self._clear, color=BORDER, width=22)
        cb.pack(fill="x", pady=2); cb.configure(fg=TEXT)

        hc = self._card(ctrl); hc.pack(fill="both", expand=True, pady=(8,0))
        tk.Label(hc, text="  Prediction History", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        self.hist = tk.Text(hc, bg="#0A0C10", fg=SUCCESS,
                            font=tkfont.Font(family="Consolas", size=11),
                            relief="flat", wrap="word", state="disabled")
        self.hist.pack(fill="both", expand=True, padx=4, pady=4)

    # ── Auto-display helpers ──────────────────────────────────────────────────
    def _wb_show_sign(self, label):
        """Show detected sign in big text and start the 5-s auto-erase timer."""
        self._sentence_lbl.configure(text=label, fg=ACCENT)
        self._wb_status_lbl.configure(text="auto-clears in 5 s", fg=SUBTEXT)
        if self._erase_job:
            try: self.app.after_cancel(self._erase_job)
            except Exception: pass
        self._erase_job = self.app.after(5000, self._wb_erase)

    def _wb_erase(self):
        """Called 5 s after last sign — clear the display."""
        self._sentence_lbl.configure(
            text="Show your hand to detect a sign…", fg=SUBTEXT)
        self._erase_job = None

    def on_enter(self):
        self._load_model()
        try:
            import mediapipe as _mp; ver=getattr(_mp,"__version__","installed")
            self.mp_status_lbl.configure(text=f"  mediapipe {ver}  ready", fg=SUCCESS)
        except ImportError:
            self.mp_status_lbl.configure(text="  mediapipe not installed!", fg=ACCENT2)
        self.app._refresh_model_status()

    def _load_model(self):
        if not os.path.exists(MODEL_FILE):
            self.ml.configure(text="model.p not found - Train first (Step 3).", fg=ACCENT2)
            self._model = None; return
        try:
            d=pickle.load(open(MODEL_FILE,'rb')); self._model=d['model']
            self._flen=d.get('feature_length',FEATURE_LEN); self._labels=d.get('labels_dict',{})
            method=d.get('method','unknown')
            if self._flen != MP_FEAT_SIZE:
                flen=self._flen; self._model=None
                self.ml.configure(text=f"Model mismatch!\nModel has {flen} features.\nMediaPipe needs {MP_FEAT_SIZE}.\nRedo Steps 2 & 3.", fg=ACCENT2); return
            icon="MP" if method=="mediapipe" else "HOG"
            self.ml.configure(text=f"Loaded  ({self._flen} features, {icon})", fg=SUCCESS)
            self.cl.configure(text="Classes:\n"+"\n".join(f"  {k} -> {v}" for k,v in self._labels.items()), fg=TEXT)
        except Exception as e:
            self.ml.configure(text=f"Error: {e}", fg=ACCENT2); self._model=None

    def _start(self):
        if self._model is None:
            messagebox.showwarning("No Model","No trained model found.\nComplete Steps 1-3 first."); return
        self.sb.configure(state="disabled"); self.pred.configure(text="Opening camera…")
        threading.Thread(target=self._start_bg, daemon=True).start()

    def _start_bg(self):
        ok = self.app.open_camera()
        if not ok:
            self.sb.configure(state="normal"); self.pred.configure(text="—"); return
        self._running = True; self.xb.configure(state="normal"); self.pred.configure(text="—")
        threading.Thread(target=self._loop, daemon=True).start()

    def _stop(self):
        self._running        = False
        self.app.cam_running = False   # signals detect loop to exit
        self.sb.configure(state="normal"); self.xb.configure(state="disabled")
        self.pred.configure(text="—")
        self.cam.configure(image="", text="Click '▶ Start Detection'  to begin")
        # Force-release cap after short delay so cap.read() unblocks on Windows
        self.app.after(300, self._force_release_cam)

    def _force_release_cam(self):
        if self.app.cap:
            try: self.app.cap.release()
            except Exception: pass
            self.app.cap = None

    def _clear(self):
        self.hist.configure(state="normal"); self.hist.delete("1.0","end"); self.hist.configure(state="disabled")

    def _loop(self):
        import numpy as _np; load_cv2()
        # Read all user settings at loop start
        fps_sleep    = settings_manager.get_fps_sleep(self.app.username)
        ui_tick_ms   = settings_manager.get_ui_tick_ms(self.app.username)
        flip_cam     = settings_manager.get_flip(self.app.username)
        confidence   = settings_manager.get_confidence(self.app.username)
        show_skel    = settings_manager.get_skeleton(self.app.username)

        self.app.after(0, lambda: self.app.status_lbl.configure(text="Checking detector…", fg=WARNING))
        try:
            detector = make_detector(None, static_mode=False, max_hands=2, confidence=confidence)
        except Exception as e:
            self.app.after(0, lambda err=e: messagebox.showerror("Detector Error",
                f"Failed to start MediaPipe:\n{err}\n\nTry: pip install mediapipe==0.10.9"))
            self._running=False; self.app.after(0, lambda: self.sb.configure(state="normal"))
            self.app.after(0, lambda: self.xb.configure(state="disabled")); return
        self.app.after(0, lambda: self.app.status_lbl.configure(
            text="Detection running  |  Show your hand", fg=SUCCESS))

        # Frame-level state
        self._det_frame  = None
        self._det_label  = None
        self._det_hist   = []
        self._det_hand   = ""      # hand indicator string for UI
        # Word builder hold-counter state

        prev = ""; no_hand_ctr = 0

        def _ui_tick():
            # --- camera frame ---
            f2 = self._det_frame
            if f2 is not None:
                self._det_frame = None
                try:
                    img = Image_mod.fromarray(cv2.cvtColor(f2, cv2.COLOR_BGR2RGB))
                    tk_img = ImageTk_mod.PhotoImage(image=img)
                    self.cam.imgtk = tk_img; self.cam.configure(image=tk_img)
                except Exception: pass

            # --- prediction label ---
            lbl = self._det_label
            if lbl is not None:
                self._det_label = None
                self.pred.configure(text="  " + lbl if lbl else "Show your hand…")

            # --- hand indicator ---
            hi = self._det_hand
            if hi:
                if hi == "Both Hands":
                    self.hand_lbl.configure(text="🤲 Both Hands", fg=PURPLE)
                elif hi == "Left Hand":
                    self.hand_lbl.configure(text="🫲 Left Hand",  fg=SUCCESS)
                elif hi == "Right Hand":
                    self.hand_lbl.configure(text="🫱 Right Hand", fg=ACCENT)
            else:
                self.hand_lbl.configure(text="")

            # --- prediction history ---
            while self._det_hist:
                entry = self._det_hist.pop(0)
                self.hist.configure(state="normal")
                self.hist.insert("end", entry + "  ")
                self.hist.see("end")
                self.hist.configure(state="disabled")

            if self._running: self.app.after(ui_tick_ms, _ui_tick)

        self.app.after(ui_tick_ms, _ui_tick)

        while self._running:
            cap = self.app.cap          # local ref prevents race condition
            if not cap: break
            ret, f = cap.read()
            if not ret: time.sleep(fps_sleep); continue
            f = cv2.resize(f, (640, 480))
            if flip_cam: f = cv2.flip(f, 1)

            # --- detect with full handedness info ---
            try:
                hand_lms, hand_labels, count_str = run_detector_full(detector, f)
            except Exception:
                hand_lms, hand_labels, count_str = [], [], ""

            if hand_lms:
                no_hand_ctr = 0
                self._det_hand = count_str

                # --- skeleton overlay (conditional) ---
                if show_skel:
                    draw_skeleton(f, hand_lms, hand_labels)

                # --- bounding box(es) per hand ---
                H_px, W_px = f.shape[:2]
                for i, hand in enumerate(hand_lms):
                    xs = [lm.x for lm in hand.landmark]
                    ys = [lm.y for lm in hand.landmark]
                    hx1 = max(0, int(min(xs)*W_px)-16)
                    hy1 = max(0, int(min(ys)*H_px)-16)
                    hx2 = min(W_px, int(max(xs)*W_px)+16)
                    hy2 = min(H_px, int(max(ys)*H_px)+16)
                    box_color = (0, 230, 118) if (hand_labels and i < len(hand_labels) and hand_labels[i]=="Left") else (255, 229, 0)
                    cv2.rectangle(f, (hx1, hy1), (hx2, hy2), box_color, 2)
                    # Hand side label on box
                    side_txt = (hand_labels[i] if hand_labels and i < len(hand_labels) else "")
                    if side_txt:
                        cv2.putText(f, side_txt, (hx1+4, hy1-6),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, box_color, 1)

                # --- feature extraction + prediction ---
                feat_arr = _np.array(extract_features(hand_lms, hand_labels), dtype=_np.float32)
                if len(feat_arr) < self._flen:
                    feat_arr = _np.pad(feat_arr, (0, self._flen - len(feat_arr)))
                else:
                    feat_arr = feat_arr[:self._flen]

                pred  = self._model.predict([feat_arr])
                label = self._labels.get(int(pred[0]), str(pred[0]))

                # --- overlay prediction on frame ---
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 2)
                x1, y1, x2, y2 = hand_bbox(f, hand_lms)
                ty = max(th + 8, y1 - 8)
                cv2.rectangle(f, (x1, ty-th-8), (x1+tw+12, ty+8), (0, 229, 255), -1)
                cv2.putText(f, label, (x1+4, ty), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,0,0), 2)

                self._det_frame = f
                self._det_label = label

                if label != prev:
                    prev = label
                    self._det_hist.append(label)

                # Auto-display detected sign (erases after 5 s)
                self.app.after(0, lambda lbl=label: self._wb_show_sign(lbl))
            else:
                no_hand_ctr += 1
                self._det_frame = f
                self._det_hand  = ""
                if no_hand_ctr > 20:
                    self._det_label = ""
                # Reset hold progress when hand leaves frame
            time.sleep(fps_sleep)

        detector.close()
        # Release cap in this thread — prevents freeze from cross-thread release
        if self.app.cap:
            try: self.app.cap.release()
            except Exception: pass
            self.app.cap = None
        self.app.after(0, lambda: self.app.status_lbl.configure(text="Detection stopped", fg=SUBTEXT))

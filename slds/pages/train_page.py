"""Train Model page (admin): train the Random Forest and save model.p."""

import os
import pickle
import threading

import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox
from tkinter import ttk

from slds.config import (
    ACCENT,
    BG,
    BORDER,
    CARD,
    DATA_PICKLE,
    MODEL_FILE,
    PANEL,
    SUBTEXT,
    SUCCESS,
    TEXT,
)
from slds.lazy import (
    RandomForestClassifier,
    accuracy_score,
    classification_report,
    load_sklearn,
    train_test_split,
)
from slds.pages.base import Base


class TrainPage(Base):
    def __init__(self, parent, app):
        super().__init__(parent, app); self._build()

    def _build(self):
        self._hdr("🧠  Train Classifier", "Train a Random Forest model on extracted landmark features.")
        body = tk.Frame(self, bg=BG, padx=28, pady=12); body.pack(fill="x")
        row  = tk.Frame(body, bg=BG); row.pack(fill="x", pady=(0,10))

        sc = self._card(row); sc.pack(side="left", padx=(0,12))
        tk.Label(sc, text="  Settings", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        si = tk.Frame(sc, bg=CARD, padx=12, pady=10); si.pack()
        tk.Label(si, text="Trees (n_estimators)", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        tk.Spinbox(si, from_=10, to=1000, textvariable=self.app.n_estimators,
                   width=8, bg=PANEL, fg=TEXT, font=self.app.f_body, relief="flat",
                   insertbackground=ACCENT, buttonbackground=BORDER).pack(anchor="w", pady=(2,8))
        self.ts = tk.DoubleVar(value=0.2)
        tk.Label(si, text="Test Split", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        tk.Scale(si, variable=self.ts, from_=0.1, to=0.5, resolution=0.05, orient="horizontal",
                 length=180, bg=CARD, fg=TEXT, troughcolor=BORDER,
                 activebackground=ACCENT, highlightthickness=0).pack(anchor="w")

        rc = self._card(row); rc.pack(side="left", fill="y")
        tk.Label(rc, text="  Last Result", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        ri = tk.Frame(rc, bg=CARD, padx=16, pady=14); ri.pack(fill="both", expand=True)
        self.av = tk.StringVar(value="—")
        tk.Label(ri, text="Accuracy", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        tk.Label(ri, textvariable=self.av, font=tkfont.Font(family="Segoe UI", size=34, weight="bold"),
                 bg=CARD, fg=SUCCESS).pack(anchor="w")
        self.ms = tk.Label(ri, text="", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT)
        self.ms.pack(anchor="w", pady=(8,0))

        row2 = tk.Frame(body, bg=BG); row2.pack(fill="x", pady=6)
        self.tb = self._btn(row2, "▶  Train Model", self._run, width=18); self.tb.pack(side="left")
        self.pg = ttk.Progressbar(row2, mode="indeterminate", length=200); self.pg.pack(side="left", padx=16)
        self._console(self, height=12)

    def on_enter(self):
        if os.path.exists(MODEL_FILE): self.ms.configure(text="model.p  OK exists", fg=SUCCESS)

    def _run(self):
        if not os.path.exists(DATA_PICKLE): messagebox.showwarning("No Dataset","Run Step 2 first."); return
        self.tb.configure(state="disabled"); self.pg.start(10)
        threading.Thread(target=self._thread, daemon=True).start()

    def _thread(self):
        try:
            load_sklearn(); self.app.log("Loading dataset…")
            d = pickle.load(open(DATA_PICKLE,'rb'))
            raw = d['data']; method = d.get('method','unknown')
            self.app.log(f"  Method: {method} | feat_size: {d.get('feat_size','?')}", "accent")
            lens=[len(r) for r in raw]; ml=max(lens)
            if len(set(lens))>1:
                self.app.log(f"  Padding to {ml} features","warning")
                raw=[r+[0.]*(ml-len(r)) for r in raw]
            import numpy as _np
            X=_np.asarray(raw,dtype=_np.float32); y=_np.asarray(d['labels'])
            self.app.log(f"  {len(X)} samples  |  {sorted(set(y))} classes")
            Xt,Xe,yt,ye=train_test_split(X,y,test_size=self.ts.get(),shuffle=True,stratify=y,random_state=42)
            self.app.log(f"  Train {len(Xt)} | Test {len(Xe)}\nTraining…")
            clf=RandomForestClassifier(n_estimators=self.app.n_estimators.get(),random_state=42)
            clf.fit(Xt,yt); acc=accuracy_score(ye,clf.predict(Xe))
            self.av.set(f"{acc*100:.1f}%")
            self.app.log(f"\nOK  Accuracy: {acc*100:.2f}%", "success")
            self.app.log(classification_report(ye, clf.predict(Xe)))
            ld=self.app.classes.labels_dict()
            with open(MODEL_FILE,'wb') as f:
                pickle.dump({'model':clf,'feature_length':ml,'labels_dict':ld,'method':'mediapipe'},f)
            self.app.log(f"Saved -> {os.path.abspath(MODEL_FILE)}", "accent")
            self.ms.configure(text="model.p  OK saved", fg=SUCCESS)
            self.app.log(f"Classes: {ld}", "success")
        except Exception as e:
            self.app.log(f"Error: {e}", "error")
        finally:
            self.pg.stop(); self.tb.configure(state="normal")

"""Learning page (user): flashcard-style gallery of sign classes and example images."""

import os
import threading
import time

import tkinter as tk
from tkinter import font as tkfont

from slds.config import (
    BG,
    BORDER,
    CARD,
    LEARN_DIR,
    PANEL,
    SUBTEXT,
    SUCCESS,
    TEXT,
    WARNING,
    class_data_dir,
    folder_name,
)
from slds.lazy import ImageTk_mod, Image_mod, load_cv2
from slds.pages.base import Base


class LearningPage(Base):
    """
    Flashcard-style learning module.
    Left: scrollable grid of class cards (with thumbnail + label).
    Right: gallery of training images for selected class.
    Read-only — no editing allowed.
    """

    THUMB_SIZE = (110, 110)
    GAL_SIZE   = (140, 140)

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._sel_idx    = None
        self._thumb_refs = []   # keep PhotoImage refs alive
        self._gal_refs   = []
        self._build()

    def _build(self):
        self._hdr("🎓  Learning Module",
                  "Browse sign language classes and view example training images.")
        body = tk.Frame(self, bg=BG, padx=28, pady=8); body.pack(fill="both", expand=True)

        # ── Left: class grid ──────────────────────────────────────────────────
        left = tk.Frame(body, bg=BG, width=260); left.pack(side="left", fill="y"); left.pack_propagate(False)
        tk.Label(left, text="Sign Classes", font=self.app.f_head, bg=BG, fg=TEXT).pack(anchor="w", pady=(0,6))

        lc = self._card(left); lc.pack(fill="both", expand=True)
        tk.Label(lc, text="  Click a class to view images",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        scroll_outer, self._cls_inner, self._cls_canvas = self._scrollable(lc, bg=CARD, show_scroll_btns=False)
        scroll_outer.pack(fill="both", expand=True, padx=4, pady=4)

        # ── Right: image gallery ───────────────────────────────────────────────
        right = tk.Frame(body, bg=BG); right.pack(side="left", fill="both", expand=True, padx=(16,0))
        self._gal_title = tk.Label(right, text="Select a class to view its images",
                                   font=self.app.f_head, bg=BG, fg=SUBTEXT)
        self._gal_title.pack(anchor="w", pady=(0,6))

        gc = self._card(right); gc.pack(fill="both", expand=True)
        tk.Label(gc, text="  Training Images (read-only)",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        scroll_outer_g, self._gal_inner, self._gal_canvas = self._scrollable(gc, bg=CARD, show_scroll_btns=False)
        scroll_outer_g.pack(fill="both", expand=True, padx=4, pady=4)

        # Initial hint
        tk.Label(self._gal_inner, text="👈  Select a class from the left panel",
                 font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=40).pack()

    def on_enter(self):
        self._refresh_classes()

    def _refresh_classes(self):
        for w in self._cls_inner.winfo_children(): w.destroy()
        self._thumb_refs.clear()
        classes = self.app.classes.classes
        if not classes:
            tk.Label(self._cls_inner, text="No classes defined yet.\nAsk admin to create classes.",
                     font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=20, wraplength=220).pack()
            return

        for i, cls in enumerate(classes):
            cnt = self.app.classes.img_count(i)
            self._class_card(i, cls, cnt)

    def _class_card(self, idx, cls, cnt):
        card = tk.Frame(self._cls_inner, bg=PANEL, pady=8, padx=8,
                        highlightthickness=1, highlightbackground=BORDER, cursor="hand2")
        card.pack(fill="x", padx=4, pady=3)

        top_row = tk.Frame(card, bg=PANEL); top_row.pack(fill="x")
        tk.Label(top_row, text=f" {idx} ", font=self.app.f_badge,
                 bg=cls["color"], fg=BG, padx=6, pady=3).pack(side="left")
        tk.Label(top_row, text=cls["name"],
                 font=tkfont.Font(family="Segoe UI", size=11, weight="bold"),
                 bg=PANEL, fg=TEXT, anchor="w").pack(side="left", padx=8, fill="x", expand=True)
        col = SUCCESS if cnt>=50 else (WARNING if cnt>0 else SUBTEXT)
        tk.Label(top_row, text=f"{cnt} imgs", font=self.app.f_lbl, bg=PANEL, fg=col).pack(side="right")

        # Thumbnail
        thumb_lbl = tk.Label(card, bg=PANEL, fg=SUBTEXT, font=self.app.f_lbl,
                              text="No image", width=12, height=5, cursor="hand2")
        thumb_lbl.pack(pady=(6,0))
        self._load_thumb_async(idx, cls, thumb_lbl)

        tk.Label(card, text="Click to view all images →",
                 font=self.app.f_lbl, bg=PANEL, fg=SUBTEXT).pack()

        # Bind click on whole card
        for w in [card, top_row, thumb_lbl] + list(card.winfo_children()):
            try: w.bind("<Button-1>", lambda e, i=idx: self._show_gallery(i))
            except Exception: pass
        card.bind("<Button-1>", lambda e, i=idx: self._show_gallery(i))

    def _load_thumb_async(self, idx, cls, lbl):
        def _do():
            try:
                load_cv2()
                dp = class_data_dir(cls["name"])
                EXTS = ('.jpg','.jpeg','.png','.bmp','.webp')
                imgs = [f for f in os.listdir(dp) if f.lower().endswith(EXTS)] if os.path.isdir(dp) else []
                if not imgs: return
                img_path = os.path.join(dp, imgs[0])
                img = Image_mod.open(img_path).convert("RGB")
                img.thumbnail(self.THUMB_SIZE, Image_mod.LANCZOS)
                tk_img = ImageTk_mod.PhotoImage(image=img)
                self._thumb_refs.append(tk_img)
                self.app.after(0, lambda: lbl.configure(image=tk_img, text=""))
            except Exception: pass
        threading.Thread(target=_do, daemon=True).start()

    def _show_gallery(self, idx):
        for w in self._gal_inner.winfo_children(): w.destroy()
        self._gal_refs.clear()
        self._sel_idx = idx
        cls = self.app.classes.classes[idx]
        # Prefer learn_content/ (admin-curated), fall back to data/ (training imgs)
        learn_d = os.path.join(LEARN_DIR, folder_name(cls["name"]))
        train_d = class_data_dir(cls["name"])
        if os.path.isdir(learn_d) and any(
            f.lower().endswith(('.jpg','.jpeg','.png','.bmp','.webp'))
            for f in os.listdir(learn_d)
        ):
            dp = learn_d; source_tag = "reference images"
        else:
            dp = train_d; source_tag = "training images"

        cnt = self.app.classes.img_count(idx)
        self._gal_title.configure(
            text=f"🖼  {cls['name']}  —  {source_tag}",
            fg=cls["color"])

        # Show description if available
        desc_file = os.path.join(learn_d, "_description.txt")
        if os.path.exists(desc_file):
            try:
                desc_txt = open(desc_file, encoding='utf-8').read().strip()
                if desc_txt:
                    desc_lbl = tk.Label(self._gal_inner, text=desc_txt,
                                        font=self.app.f_body, bg=CARD, fg=TEXT,
                                        anchor="w", padx=12, pady=8,
                                        wraplength=600, justify="left")
                    desc_lbl.pack(fill="x")
                    tk.Frame(self._gal_inner, bg=BORDER, height=1).pack(fill="x", padx=8, pady=4)
            except Exception: pass

        EXTS = ('.jpg','.jpeg','.png','.bmp','.webp')
        if not os.path.isdir(dp):
            tk.Label(self._gal_inner,
                     text="No images available yet for this class.",
                     font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=40).pack()
            return

        img_files = sorted(f for f in os.listdir(dp) if f.lower().endswith(EXTS))
        if not img_files:
            tk.Label(self._gal_inner, text="No images found.",
                     font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=40).pack()
            return

        tk.Label(self._gal_inner, text=f"Loading {len(img_files)} images…",
                 font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack()
        threading.Thread(target=self._load_gallery, args=(dp, img_files, idx), daemon=True).start()

    def _load_gallery(self, dp, img_files, idx):
        load_cv2()
        COLS = 4
        # Create a grid frame on main thread
        def _setup():
            for w in self._gal_inner.winfo_children(): w.destroy()
            self._grid = tk.Frame(self._gal_inner, bg=CARD)
            self._grid.pack(fill="both", expand=True)
        self.app.after(0, _setup)
        time.sleep(0.05)  # let setup run

        loaded = 0
        for i, fn in enumerate(img_files[:200]):  # cap at 200 for performance
            try:
                img = Image_mod.open(os.path.join(dp, fn)).convert("RGB")
                img.thumbnail(self.GAL_SIZE, Image_mod.LANCZOS)
                tk_img = ImageTk_mod.PhotoImage(image=img)
                self._gal_refs.append(tk_img)
                row_i = i // COLS; col_i = i % COLS
                def _place(t=tk_img, r=row_i, c=col_i, name=fn):
                    frm = tk.Frame(self._grid, bg=CARD, padx=4, pady=4)
                    frm.grid(row=r, column=c, padx=4, pady=4)
                    tk.Label(frm, image=t, bg=CARD).pack()
                    tk.Label(frm, text=name[:14], font=self.app.f_lbl,
                             bg=CARD, fg=SUBTEXT).pack()
                self.app.after(0, _place)
                loaded += 1
            except Exception: pass
            if i % 8 == 0: time.sleep(0.01)

        if loaded < len(img_files):
            def _notice():
                tk.Label(self._gal_inner, text=f"(Showing first 200 of {len(img_files)} images)",
                         font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack()
            self.app.after(200, _notice)

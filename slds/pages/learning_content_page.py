"""Learning Content page (admin): curate reference images and descriptions."""

import os
import threading

import tkinter as tk
from tkinter import messagebox

from slds.config import (
    ACCENT,
    ACCENT2,
    BG,
    BORDER,
    CARD,
    LEARN_DIR,
    PANEL,
    PURPLE,
    SUBTEXT,
    SUCCESS,
    TEXT,
    folder_name,
)
from slds.lazy import ImageTk_mod, Image_mod, cv2, load_cv2
from slds.pages.base import Base


class LearningContentPage(Base):
    """
    Admin manages what users see in the Learning Module.
    Per class: upload reference images, add description, edit label, remove images.
    Stored in learn_content/<ClassName>/ (separate from training data/).
    """

    THUMB_W, THUMB_H = 100, 100

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._sel_cls   = None
        self._thumb_refs = []
        self._build()
        self.app.classes.subscribe(self._refresh_cls_list)

    # ── build ─────────────────────────────────────────────────────────────────
    def _build(self):
        self._hdr("📚  Learning Content Manager",
                  "Upload and manage the sign images & descriptions that users see in the Learning Module.")

        body = tk.Frame(self, bg=BG, padx=24, pady=10)
        body.pack(fill="both", expand=True)

        # ── Left column: class list ───────────────────────────────────────────
        left = tk.Frame(body, bg=BG, width=230)
        left.pack(side="left", fill="y", padx=(0,14))
        left.pack_propagate(False)

        tk.Label(left, text="Classes", font=self.app.f_head, bg=BG, fg=TEXT).pack(anchor="w", pady=(0,6))
        lc = self._card(left); lc.pack(fill="both", expand=True)
        tk.Label(lc, text="  Select class to manage content",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        scroll_outer, self._cls_inner, _ = self._scrollable(lc, bg=CARD, show_scroll_btns=False)
        scroll_outer.pack(fill="both", expand=True, padx=4, pady=4)

        # ── Right column: content editor ──────────────────────────────────────
        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)

        # Title row
        self._content_title = tk.Label(right, text="Select a class from the left",
                                        font=self.app.f_head, bg=BG, fg=SUBTEXT)
        self._content_title.pack(anchor="w", pady=(0,6))

        # Action toolbar
        self._toolbar = tk.Frame(right, bg=BG)
        self._toolbar.pack(fill="x", pady=(0,8))
        self._add_img_btn = self._btn(self._toolbar, "＋ Add Images",
                                       self._add_images, color=SUCCESS, width=14)
        self._add_img_btn.pack(side="left", padx=(0,6))
        self._add_img_btn.configure(state="disabled")
        self._edit_desc_btn = self._btn(self._toolbar, "✏  Edit Description",
                                         self._edit_desc, color=PURPLE, width=18)
        self._edit_desc_btn.pack(side="left", padx=(0,6))
        self._edit_desc_btn.configure(state="disabled")
        self._clear_btn = self._btn(self._toolbar, "🗑  Clear All",
                                     self._clear_all, color=ACCENT2, width=12)
        self._clear_btn.pack(side="left")
        self._clear_btn.configure(state="disabled")

        # Description card
        self._desc_card = self._card(right)
        self._desc_card.pack(fill="x", pady=(0,8))
        tk.Label(self._desc_card, text="  Sign Description / Label",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        self._desc_lbl = tk.Label(self._desc_card,
                                   text="No class selected",
                                   font=self.app.f_body, bg=CARD, fg=SUBTEXT,
                                   anchor="w", padx=12, pady=8, wraplength=700, justify="left")
        self._desc_lbl.pack(fill="x")

        # Image grid with scroll
        img_card = self._card(right); img_card.pack(fill="both", expand=True)
        tk.Label(img_card, text="  Reference Images  (users see these in Learning Module)",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        scroll_outer_g, self._img_grid_outer, _ = self._scrollable(img_card, bg=CARD, show_scroll_btns=False)
        scroll_outer_g.pack(fill="both", expand=True, padx=4, pady=4)

        # Placeholder
        self._img_placeholder = tk.Label(self._img_grid_outer,
                                          text="No images yet.\nClick '＋ Add Images' to upload.",
                                          font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=30)
        self._img_placeholder.pack()

        self._refresh_cls_list()

    def on_enter(self):
        self._refresh_cls_list()

    # ── class list ────────────────────────────────────────────────────────────
    def _refresh_cls_list(self):
        for w in self._cls_inner.winfo_children(): w.destroy()
        for i, cls in enumerate(self.app.classes.classes):
            cnt = self._learn_count(cls["name"])
            self._cls_row(i, cls, cnt)

    def _cls_row(self, idx, cls, cnt):
        active = (self._sel_cls == idx)
        bg2 = ACCENT if active else CARD
        fg2 = BG if active else TEXT
        row = tk.Frame(self._cls_inner, bg=bg2, pady=6, cursor="hand2",
                       highlightthickness=1,
                       highlightbackground=ACCENT if active else BORDER)
        row.pack(fill="x", padx=2, pady=2)
        tk.Label(row, text=f"  {idx} ", font=self.app.f_badge,
                 bg=cls["color"], fg=BG, padx=5).pack(side="left", padx=(4,8))
        tk.Label(row, text=cls["name"], font=self.app.f_body,
                 bg=bg2, fg=fg2, anchor="w").pack(side="left", fill="x", expand=True)
        col = SUCCESS if cnt>0 else SUBTEXT
        tk.Label(row, text=f"{cnt} imgs", font=self.app.f_lbl,
                 bg=bg2, fg=col if not active else BG).pack(side="right", padx=8)
        for w in [row]+list(row.winfo_children()):
            w.bind("<Button-1>", lambda e, i=idx: self._select_cls(i))

    def _select_cls(self, idx):
        self._sel_cls = idx
        self._refresh_cls_list()
        cls = self.app.classes.classes[idx]
        self._content_title.configure(
            text=f"📚  {cls['name']}  —  Learning Content",
            fg=cls["color"])
        for btn in [self._add_img_btn, self._edit_desc_btn, self._clear_btn]:
            btn.configure(state="normal")
        self._load_desc(cls["name"])
        self._load_images(cls["name"])

    # ── learn_content helpers ─────────────────────────────────────────────────
    def _learn_dir(self, cls_name):
        return os.path.join(LEARN_DIR, folder_name(cls_name))

    def _learn_count(self, cls_name):
        d = self._learn_dir(cls_name)
        EXTS = ('.jpg','.jpeg','.png','.bmp','.webp')
        if not os.path.isdir(d): return 0
        return sum(1 for f in os.listdir(d) if f.lower().endswith(EXTS))

    def _desc_file(self, cls_name):
        return os.path.join(self._learn_dir(cls_name), "_description.txt")

    def _load_desc(self, cls_name):
        df = self._desc_file(cls_name)
        if os.path.exists(df):
            try:
                txt = open(df, encoding='utf-8').read().strip()
                self._desc_lbl.configure(text=txt or "(No description set)", fg=TEXT)
                return
            except Exception: pass
        self._desc_lbl.configure(text="(No description set — click ✏ Edit Description)",
                                  fg=SUBTEXT)

    def _save_desc(self, cls_name, text):
        d = self._learn_dir(cls_name)
        os.makedirs(d, exist_ok=True)
        with open(self._desc_file(cls_name), 'w', encoding='utf-8') as f:
            f.write(text)

    def _load_images(self, cls_name):
        for w in self._img_grid_outer.winfo_children(): w.destroy()
        self._thumb_refs.clear()
        d = self._learn_dir(cls_name)
        EXTS = ('.jpg','.jpeg','.png','.bmp','.webp')
        imgs = sorted(f for f in os.listdir(d) if f.lower().endswith(EXTS)) if os.path.isdir(d) else []

        if not imgs:
            tk.Label(self._img_grid_outer,
                     text="No reference images yet.\nClick '＋ Add Images' to upload.",
                     font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=30).pack()
            return

        # Grid frame (4 cols)
        grid_frame = tk.Frame(self._img_grid_outer, bg=CARD)
        grid_frame.pack(fill="both", expand=True, padx=4, pady=4)
        COLS = 5
        for i, fn in enumerate(imgs):
            col_i = i % COLS; row_i = i // COLS
            cell = tk.Frame(grid_frame, bg=CARD, padx=4, pady=4)
            cell.grid(row=row_i, column=col_i, padx=4, pady=4, sticky="nw")
            # Thumbnail placeholder (lazy loaded)
            img_lbl = tk.Label(cell, bg=PANEL, width=12, height=6,
                               text="⋯", fg=SUBTEXT, font=self.app.f_lbl)
            img_lbl.pack()
            self._load_thumb_async(os.path.join(d, fn), img_lbl)
            # Filename label
            tk.Label(cell, text=fn[:12], font=self.app.f_lbl,
                     bg=CARD, fg=SUBTEXT).pack()
            # Remove button
            tk.Button(cell, text="🗑 Remove", font=self.app.f_lbl,
                      bg=BORDER, fg=ACCENT2, relief="flat", cursor="hand2",
                      command=lambda f=fn, cn=cls_name: self._remove_image(cn, f)
                      ).pack(fill="x", pady=(2,0))

    def _load_thumb_async(self, path, lbl):
        def _do():
            try:
                load_cv2()
                img = Image_mod.open(path).convert("RGB")
                img.thumbnail((self.THUMB_W, self.THUMB_H), Image_mod.LANCZOS)
                tk_img = ImageTk_mod.PhotoImage(image=img)
                self._thumb_refs.append(tk_img)
                self.app.after(0, lambda: lbl.configure(image=tk_img, text="", width=0, height=0))
            except Exception: pass
        threading.Thread(target=_do, daemon=True).start()

    # ── actions ───────────────────────────────────────────────────────────────
    def _add_images(self):
        if self._sel_cls is None: return
        from tkinter import filedialog
        paths = filedialog.askopenfilenames(
            title="Select reference images for learning",
            filetypes=[("Image files","*.jpg *.jpeg *.png *.bmp *.webp"),("All files","*.*")])
        if not paths: return
        cls_name = self.app.classes.classes[self._sel_cls]["name"]
        d = self._learn_dir(cls_name); os.makedirs(d, exist_ok=True)
        EXTS = {".jpg",".jpeg",".png",".bmp",".webp"}
        existing = [f for f in os.listdir(d) if os.path.splitext(f)[1].lower() in EXTS]
        start = len(existing); copied = 0
        load_cv2()
        for src in paths:
            try:
                img = cv2.imread(src)
                if img is None: continue
                cv2.imwrite(os.path.join(d, f"ref_{start+copied:04d}.jpg"), img)
                copied += 1
            except Exception: pass
        self._refresh_cls_list()
        self._load_images(cls_name)
        messagebox.showinfo("Done", f"Added {copied} reference image(s) for '{cls_name}'.")

    def _edit_desc(self):
        if self._sel_cls is None: return
        cls_name = self.app.classes.classes[self._sel_cls]["name"]
        df = self._desc_file(cls_name)
        current = ""
        if os.path.exists(df):
            try: current = open(df, encoding='utf-8').read().strip()
            except Exception: pass
        # Simple dialog
        dlg = tk.Toplevel(self)
        dlg.title(f"Edit Description — {cls_name}")
        dlg.geometry("500x260"); dlg.configure(bg=BG); dlg.grab_set()
        tk.Label(dlg, text=f"Description for: {cls_name}",
                 font=self.app.f_head, bg=BG, fg=TEXT).pack(padx=20, pady=(16,6), anchor="w")
        tk.Label(dlg, text="This text is shown to users in the Learning Module.",
                 font=self.app.f_lbl, bg=BG, fg=SUBTEXT).pack(padx=20, anchor="w")
        txt = tk.Text(dlg, bg=PANEL, fg=TEXT, font=self.app.f_body,
                      relief="flat", wrap="word", height=6, insertbackground=ACCENT)
        txt.pack(fill="x", padx=20, pady=8)
        txt.insert("1.0", current)
        def _save():
            text = txt.get("1.0","end").strip()
            self._save_desc(cls_name, text)
            self._load_desc(cls_name)
            dlg.destroy()
        btn_row = tk.Frame(dlg, bg=BG); btn_row.pack()
        tk.Button(btn_row, text="Save", bg=SUCCESS, fg=BG, font=self.app.f_head,
                  relief="flat", cursor="hand2", padx=20, pady=6,
                  command=_save).pack(side="left", padx=6)
        tk.Button(btn_row, text="Cancel", bg=BORDER, fg=TEXT, font=self.app.f_lbl,
                  relief="flat", cursor="hand2", padx=14, pady=6,
                  command=dlg.destroy).pack(side="left")

    def _remove_image(self, cls_name, filename):
        if not messagebox.askyesno("Remove", f'Remove "{filename}" from learning content?'): return
        path = os.path.join(self._learn_dir(cls_name), filename)
        try: os.remove(path)
        except Exception as e: messagebox.showerror("Error", str(e)); return
        self._refresh_cls_list()
        self._load_images(cls_name)

    def _clear_all(self):
        if self._sel_cls is None: return
        cls_name = self.app.classes.classes[self._sel_cls]["name"]
        d = self._learn_dir(cls_name)
        if not messagebox.askyesno("Clear All",
            f'Remove ALL reference images for "{cls_name}"?\n(Description is kept)'): return
        EXTS = {".jpg",".jpeg",".png",".bmp",".webp"}
        removed = 0
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if os.path.splitext(fn)[1].lower() in EXTS:
                    try: os.remove(os.path.join(d, fn)); removed += 1
                    except Exception: pass
        self._refresh_cls_list()
        self._load_images(cls_name)
        messagebox.showinfo("Cleared", f"Removed {removed} image(s) for '{cls_name}'.")

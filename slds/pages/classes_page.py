"""Class Manager page (admin): add, rename, reorder, delete sign classes."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox
from tkinter import simpledialog

from slds.config import ACCENT, ACCENT2, BG, BORDER, CARD, SUBTEXT, SUCCESS, TEXT, WARNING
from slds.pages.base import Base


class ClassesPage(Base):
    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.app.classes.subscribe(self._refresh)
        self._build()

    def _build(self):
        self._hdr("✦  Class Manager",
                  "Define your custom sign classes. Add, rename, reorder or delete.")
        body = tk.Frame(self, bg=BG, padx=28, pady=14); body.pack(fill="both", expand=True)

        # Left: class list with ▲▼ scroll
        left = tk.Frame(body, bg=BG); left.pack(side="left", fill="both", expand=True, padx=(0,16))
        tb = tk.Frame(left, bg=BG); tb.pack(fill="x", pady=(0,8))
        tk.Label(tb, text="Your Sign Classes", font=self.app.f_head, bg=BG, fg=TEXT).pack(side="left")
        self._btn(tb, "+ Add Class", self._add, color=SUCCESS, width=12).pack(side="right")

        lc = self._card(left); lc.pack(fill="both", expand=True)
        tk.Label(lc, text="  Classes   (▲▼ reorder  ✏ rename  🗑 delete)",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")

        # Scrollable class list
        scroll_outer, self.li, self._cls_canvas = self._scrollable(
            lc, bg=CARD, show_scroll_btns=False)
        scroll_outer.pack(fill="both", expand=True, padx=4, pady=4)

        # Right: tips + stats
        right = tk.Frame(body, bg=BG, width=270)
        right.pack(side="left", fill="y"); right.pack_propagate(False)
        tc = self._card(right); tc.pack(fill="x", pady=(0,12))
        tk.Label(tc, text="  Tips", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        tk.Label(tc, text=(
            "- Any name works — words, letters,\n"
            "  numbers, even emoji  🤙✌🖐\n\n"
            "- Aim for 100+ images per class\n\n"
            "- After editing -> Collect Images"),
            font=self.app.f_lbl, bg=CARD, fg=TEXT, justify="left", padx=12, pady=10).pack(fill="x")

        self.sc = self._card(right); self.sc.pack(fill="x")
        tk.Label(self.sc, text="  Dataset Stats", font=self.app.f_badge,
                 bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        self.si = tk.Frame(self.sc, bg=CARD, padx=12, pady=8); self.si.pack(fill="x")

        pf = tk.Frame(right, bg=BG); pf.pack(fill="x", pady=12)
        self._btn(pf, "▶  Collect Images ->",
                  lambda: self.app.show_page("collect"), color=ACCENT, width=22).pack(fill="x")
        self._refresh()

    def on_enter(self): self._refresh()

    def _refresh(self):
        for w in self.li.winfo_children(): w.destroy()
        for i, c in enumerate(self.app.classes.classes): self._row(i, c)
        self._stats()

    def _row(self, idx, cls):
        row = tk.Frame(self.li, bg=CARD, pady=5); row.pack(fill="x", padx=4, pady=2)
        tk.Label(row, text=f"  {idx}  ", font=self.app.f_badge,
                 bg=cls["color"], fg=BG, padx=6, pady=4).pack(side="left", padx=(6,10))
        tk.Label(row, text=cls["name"],
                 font=tkfont.Font(family="Segoe UI", size=11, weight="bold"),
                 bg=CARD, fg=TEXT, anchor="w").pack(side="left", fill="x", expand=True)
        cnt = self.app.classes.img_count(idx)
        cc  = SUCCESS if cnt>=50 else (WARNING if cnt>0 else SUBTEXT)
        tk.Label(row, text=f"{cnt} imgs", font=self.app.f_lbl, bg=CARD, fg=cc).pack(side="left", padx=8)
        ac = tk.Frame(row, bg=CARD); ac.pack(side="right", padx=6)
        cid = cls["id"]
        tk.Button(ac, text="✏", font=self.app.f_lbl, bg=BORDER, fg=TEXT, relief="flat",
                  cursor="hand2", padx=5, command=lambda c=cid: self._rename(c)).pack(side="left", padx=2)
        if idx > 0:
            tk.Button(ac, text="▲", font=self.app.f_lbl, bg=BORDER, fg=TEXT, relief="flat",
                      cursor="hand2", padx=5, command=lambda i=idx: self._move(i,i-1)).pack(side="left", padx=2)
        if idx < len(self.app.classes.classes)-1:
            tk.Button(ac, text="▼", font=self.app.f_lbl, bg=BORDER, fg=TEXT, relief="flat",
                      cursor="hand2", padx=5, command=lambda i=idx: self._move(i,i+1)).pack(side="left", padx=2)
        tk.Button(ac, text="🗑", font=self.app.f_lbl, bg=BORDER, fg=ACCENT2, relief="flat",
                  cursor="hand2", padx=5, command=lambda c=cid,n=cls["name"]: self._delete(c,n)
                  ).pack(side="left", padx=2)

    def _stats(self):
        for w in self.si.winfo_children(): w.destroy()
        total = 0
        for i, c in enumerate(self.app.classes.classes):
            cnt = self.app.classes.img_count(i); total += cnt
            col = SUCCESS if cnt>=50 else (WARNING if cnt>0 else SUBTEXT)
            r = tk.Frame(self.si, bg=CARD); r.pack(fill="x", pady=1)
            tk.Label(r, text=f"  {c['name'][:14]}", font=self.app.f_lbl,
                     bg=CARD, fg=TEXT, anchor="w", width=14).pack(side="left")
            bg2 = tk.Frame(r, bg=BORDER, width=80, height=8); bg2.pack(side="left", padx=4); bg2.pack_propagate(False)
            if cnt>0: tk.Frame(bg2, bg=col, width=min(int(80*cnt/100),80), height=8).place(x=0,y=0)
            tk.Label(r, text=str(cnt), font=self.app.f_lbl, bg=CARD, fg=col).pack(side="left")
        tk.Label(self.si, text=f"Total: {total} images", font=self.app.f_badge, bg=CARD, fg=SUBTEXT).pack(anchor="w", pady=(6,0))

    def _add(self):
        n = simpledialog.askstring("Add Class",
            "Enter a name for the new sign class\n(e.g. Hello · Stop · Peace 🤙):", parent=self)
        if n and not self.app.classes.add(n): messagebox.showwarning("Invalid", "Name cannot be empty.")

    def _rename(self, cid):
        c = next((x for x in self.app.classes.classes if x["id"]==cid), None)
        if not c: return
        n = simpledialog.askstring("Rename", f'Rename "{c["name"]}" to:', initialvalue=c["name"], parent=self)
        if n: self.app.classes.rename(cid, n)

    def _delete(self, cid, name):
        if messagebox.askyesno("Delete", f'Delete class "{name}"?\n(Collected images on disk are kept.)'):
            self.app.classes.remove(cid)

    def _move(self, fi, ti): self.app.classes.reorder(fi, ti)

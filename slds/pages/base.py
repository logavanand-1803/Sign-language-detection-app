"""Base page class with shared UI helpers (header, card, button, console, scroll area)."""

import tkinter as tk
from tkinter import ttk

from slds.config import ACCENT, ACCENT2, BG, BORDER, CARD, SUBTEXT, SUCCESS, TEXT, WARNING


class Base(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG); self.app = app

    def on_enter(self): pass

    def _hdr(self, title, sub):
        h = tk.Frame(self, bg=BG, pady=18, padx=28); h.pack(fill="x")
        tk.Label(h, text=title, font=self.app.f_title, bg=BG, fg=TEXT).pack(anchor="w")
        tk.Label(h, text=sub,   font=self.app.f_body,  bg=BG, fg=SUBTEXT).pack(anchor="w")
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=28)

    def _card(self, parent, **kw):
        return tk.Frame(parent, bg=CARD, highlightthickness=1,
                        highlightbackground=BORDER, **kw)

    def _btn(self, parent, text, cmd, color=ACCENT, width=14):
        return tk.Button(parent, text=text, command=cmd,
                         bg=color, fg=BG if color not in (BORDER,"#2A3045") else TEXT,
                         font=self.app.f_head, relief="flat", cursor="hand2",
                         width=width, activebackground=TEXT, activeforeground=BG,
                         padx=10, pady=7)

    def _console(self, parent, height=8):
        f = self._card(parent); f.pack(fill="both", expand=True, padx=28, pady=(4,20))
        tk.Label(f, text="  Console Output", font=self.app.f_badge,
                 bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        txt = tk.Text(f, bg="#0A0C10", fg="#B0FFCC", font=self.app.f_mono,
                      height=height, relief="flat", wrap="word", insertbackground=ACCENT)
        txt.pack(fill="both", expand=True, padx=4, pady=4)
        for t,c in [("info","#B0FFCC"),("success",SUCCESS),("warning",WARNING),
                    ("error",ACCENT2),("accent",ACCENT)]:
            txt.tag_configure(t, foreground=c)
        sb = ttk.Scrollbar(txt, command=txt.yview)
        txt.configure(yscrollcommand=sb.set); sb.pack(side="right", fill="y")
        self.console = txt; return txt

    def _scrollable(self, parent, bg=CARD, show_scroll_btns=False):
        """
        Create a scrollable area with optional ▲ ▼ buttons.
        Returns (outer_frame, inner_frame, canvas).
        inner_frame is where you pack child widgets.
        """
        outer = tk.Frame(parent, bg=bg)

        if show_scroll_btns:
            up_btn = tk.Button(outer, text="▲  Scroll Up", font=self.app.f_lbl,
                               bg=BORDER, fg=TEXT, relief="flat", cursor="hand2", pady=2)
            up_btn.pack(fill="x")

        sf = tk.Frame(outer, bg=bg); sf.pack(fill="both", expand=True)
        canvas = tk.Canvas(sf, bg=bg, highlightthickness=0)
        sb = ttk.Scrollbar(sf, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=bg)
        win = canvas.create_window((0,0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(win, width=e.width))

        # Mouse wheel
        def _wheel(e):
            canvas.yview_scroll(int(-1*(e.delta/120)), "units")
        for w in [canvas, inner, outer]:
            w.bind("<MouseWheel>", _wheel)

        if show_scroll_btns:
            dn_btn = tk.Button(outer, text="▼  Scroll Down", font=self.app.f_lbl,
                               bg=BORDER, fg=TEXT, relief="flat", cursor="hand2", pady=2)
            dn_btn.pack(fill="x")
            up_btn.configure(command=lambda: canvas.yview_scroll(-3, "units"))
            dn_btn.configure(command=lambda: canvas.yview_scroll(3, "units"))

        return outer, inner, canvas

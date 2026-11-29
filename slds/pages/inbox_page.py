"""Inbox page (user): read admin messages and send reports/feedback."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

from slds.config import ACCENT, ACCENT2, BG, BORDER, CARD, PANEL, SUBTEXT, SUCCESS, TEXT
from slds.managers.messages import messages_manager
from slds.pages.base import Base


class UserInboxPage(Base):
    """
    Two tabs:
      1. Inbox — messages from admin (announcements, alerts)
      2. Report — write suggestions / bugs / feedback to admin
    """

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._sel_msg = None
        self._build()

    def _build(self):
        self._hdr("📬  Inbox & Reports",
                  "Messages from admin + send your suggestions or feedback.")

        body = tk.Frame(self, bg=BG, padx=24, pady=8); body.pack(fill="both", expand=True)

        # Tab strip
        tab_row = tk.Frame(body, bg=BG); tab_row.pack(fill="x", pady=(0,10))
        self._tab_var = tk.StringVar(value="inbox")
        self._tab_frames = {}
        self._tab_btns = {}
        for tab_key, tab_lbl in [("inbox","📥  Inbox"), ("report","📝  Send Report")]:
            b = tk.Button(tab_row, text=tab_lbl, font=self.app.f_body,
                          bg=CARD, fg=SUBTEXT, relief="flat", cursor="hand2",
                          padx=18, pady=7,
                          command=lambda k=tab_key: self._switch_tab(k))
            b.pack(side="left", padx=(0,4))
            self._tab_btns[tab_key] = b

        # Panels — NOT packed here; _switch_tab manages pack/pack_forget
        self._inbox_panel = tk.Frame(body, bg=BG)
        self._report_panel = tk.Frame(body, bg=BG)
        self._tab_frames = {"inbox": self._inbox_panel, "report": self._report_panel}

        self._build_inbox_panel()
        self._build_report_panel()
        self._switch_tab("inbox")

    def _switch_tab(self, key):
        self._tab_var.set(key)
        for k, f in self._tab_frames.items():
            if k == key: f.pack(fill="both", expand=True)
            else: f.pack_forget()
        for k, b in self._tab_btns.items():
            b.configure(bg=CARD if k==key else BG,
                        fg=ACCENT if k==key else SUBTEXT)

    def _build_inbox_panel(self):
        p = self._inbox_panel
        two = tk.Frame(p, bg=BG); two.pack(fill="both", expand=True)

        # Left: message list
        left = tk.Frame(two, bg=BG, width=260); left.pack(side="left", fill="y"); left.pack_propagate(False)
        hdr_row = tk.Frame(left, bg=BG); hdr_row.pack(fill="x", pady=(0,6))
        tk.Label(hdr_row, text="Messages", font=self.app.f_head, bg=BG, fg=TEXT).pack(side="left")
        self._unread_badge = tk.Label(hdr_row, text="", font=self.app.f_lbl,
                                      bg=ACCENT2, fg="#fff", padx=6, pady=1)
        self._unread_badge.pack(side="left", padx=8)
        tk.Button(hdr_row, text="Refresh", font=self.app.f_lbl, bg=BORDER, fg=TEXT,
                  relief="flat", cursor="hand2", padx=8,
                  command=self._refresh_inbox).pack(side="right")

        msg_card = self._card(left); msg_card.pack(fill="both", expand=True)
        tk.Label(msg_card, text="  From Admin", font=self.app.f_badge,
                 bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        scroll_outer, self._msg_list, _ = self._scrollable(msg_card, bg=CARD, show_scroll_btns=False)
        scroll_outer.pack(fill="both", expand=True, padx=2, pady=2)

        # Right: message content
        right = tk.Frame(two, bg=BG); right.pack(side="left", fill="both", expand=True, padx=(14,0))
        tk.Label(right, text="Message", font=self.app.f_head, bg=BG, fg=TEXT).pack(anchor="w", pady=(0,6))
        self._msg_content_card = self._card(right)
        self._msg_content_card.pack(fill="both", expand=True)
        tk.Label(self._msg_content_card,
                 text="  Select a message from the list",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        self._msg_subject_lbl = tk.Label(self._msg_content_card,
                                          text="No message selected",
                                          font=self.app.f_head, bg=CARD, fg=SUBTEXT,
                                          anchor="w", padx=14, pady=10)
        self._msg_subject_lbl.pack(fill="x")
        self._msg_meta_lbl = tk.Label(self._msg_content_card, text="",
                                       font=self.app.f_lbl, bg=CARD, fg=SUBTEXT,
                                       anchor="w", padx=14)
        self._msg_meta_lbl.pack(fill="x")
        tk.Frame(self._msg_content_card, bg=BORDER, height=1).pack(fill="x", padx=12, pady=4)
        self._msg_body_txt = tk.Text(self._msg_content_card,
                                     bg=CARD, fg=TEXT, font=self.app.f_body,
                                     relief="flat", wrap="word", state="disabled",
                                     padx=14, pady=10)
        self._msg_body_txt.pack(fill="both", expand=True)
        del_btn_row = tk.Frame(self._msg_content_card, bg=CARD, pady=6); del_btn_row.pack(fill="x")
        self._del_msg_btn = tk.Button(del_btn_row, text="🗑  Delete Message",
                                      font=self.app.f_lbl, bg=BORDER, fg=ACCENT2,
                                      relief="flat", cursor="hand2", padx=14,
                                      command=self._delete_selected_msg, state="disabled")
        self._del_msg_btn.pack(side="right", padx=12)

    def _build_report_panel(self):
        p = self._report_panel
        tk.Label(p, text="Send Report / Suggestion to Admin",
                 font=self.app.f_head, bg=BG, fg=TEXT).pack(anchor="w", pady=(0,8))
        form = self._card(p); form.pack(fill="x", pady=(0,10))
        tk.Label(form, text="  New Report", font=self.app.f_badge,
                 bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        fi = tk.Frame(form, bg=CARD, padx=20, pady=14); fi.pack(fill="x")

        # Category
        tk.Label(fi, text="Category", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        self._report_cat = tk.StringVar(value="suggestion")
        cat_row = tk.Frame(fi, bg=CARD); cat_row.pack(fill="x", pady=(4,10))
        for cat, emoji in [("suggestion","💡 Suggestion"),("bug","🐛 Bug Report"),
                           ("feedback","⭐ Feedback"),("other","📌 Other")]:
            tk.Radiobutton(cat_row, text=emoji, variable=self._report_cat, value=cat,
                           bg=CARD, fg=TEXT, selectcolor=ACCENT, activebackground=CARD,
                           font=self.app.f_body, cursor="hand2").pack(side="left", padx=(0,12))

        # Subject
        tk.Label(fi, text="Subject", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        self._report_subject = tk.Entry(fi, bg=PANEL, fg=TEXT, font=self.app.f_body,
                                         relief="flat", insertbackground=ACCENT)
        self._report_subject.pack(fill="x", ipady=6, pady=(4,10))

        # Body
        tk.Label(fi, text="Message / Details", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        self._report_body = tk.Text(fi, bg=PANEL, fg=TEXT, font=self.app.f_body,
                                     relief="flat", height=8, wrap="word",
                                     insertbackground=ACCENT)
        self._report_body.pack(fill="x", pady=(4,10))

        self._report_err = tk.Label(fi, text="", font=self.app.f_lbl, bg=CARD, fg=ACCENT2)
        self._report_err.pack(anchor="w")
        tk.Button(fi, text="  📤  Send Report  ", font=self.app.f_head,
                  bg=ACCENT, fg=BG, relief="flat", cursor="hand2",
                  padx=20, pady=8,
                  command=self._send_report).pack(anchor="w", pady=(6,0))

        # Previous reports
        tk.Label(p, text="Your Previous Reports",
                 font=self.app.f_head, bg=BG, fg=TEXT).pack(anchor="w", pady=(14,6))
        rpt_card = self._card(p); rpt_card.pack(fill="both", expand=True)
        tk.Label(rpt_card, text="  Sent  (admin replies shown here)",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        scroll_outer, self._my_reports_inner, _ = self._scrollable(rpt_card, bg=CARD, show_scroll_btns=False)
        scroll_outer.pack(fill="both", expand=True, padx=2, pady=2)

    def on_enter(self):
        self._refresh_inbox()
        self._refresh_my_reports()

    def _refresh_inbox(self):
        for w in self._msg_list.winfo_children(): w.destroy()
        msgs = messages_manager.get_inbox(self.app.username)
        unread = messages_manager.unread_count(self.app.username)
        if unread > 0:
            self._unread_badge.configure(text=f" {unread} unread ")
            self._unread_badge.pack(side="left", padx=8)
        else:
            self._unread_badge.pack_forget()

        if not msgs:
            tk.Label(self._msg_list, text="No messages yet.",
                     font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=20).pack()
            return
        for msg in msgs:
            self._msg_row(msg)

    def _msg_row(self, msg):
        unread = not msg.get("read", False)
        bg2 = PANEL if unread else CARD
        row = tk.Frame(self._msg_list, bg=bg2, pady=6, cursor="hand2",
                       highlightthickness=1,
                       highlightbackground=ACCENT if unread else BORDER)
        row.pack(fill="x", padx=2, pady=2)
        # Type icon
        type_icons = {"announcement": "📢", "new_content": "📚", "alert": "⚠", "general": "✉"}
        icon = type_icons.get(msg.get("type",""), "✉")
        tk.Label(row, text=icon, font=("Segoe UI Emoji", 14),
                 bg=bg2).pack(side="left", padx=(8,6))
        info_col = tk.Frame(row, bg=bg2); info_col.pack(side="left", fill="x", expand=True)
        subject_col = ACCENT if unread else TEXT
        tk.Label(info_col, text=msg["subject"][:30],
                 font=self.app.f_body if not unread else tkfont.Font(family="Segoe UI",size=10,weight="bold"),
                 bg=bg2, fg=subject_col, anchor="w").pack(anchor="w")
        tk.Label(info_col, text=f"From: {msg['from']}  •  {msg['timestamp']}",
                 font=self.app.f_lbl, bg=bg2, fg=SUBTEXT, anchor="w").pack(anchor="w")
        for w in [row]+list(row.winfo_children())+list(info_col.winfo_children()):
            w.bind("<Button-1>", lambda e, m=msg: self._open_msg(m))

    def _open_msg(self, msg):
        self._sel_msg = msg
        messages_manager.mark_read(msg["id"])
        self._msg_subject_lbl.configure(text=msg["subject"], fg=TEXT)
        self._msg_meta_lbl.configure(
            text=f"From: {msg['from']}   •   Type: {msg.get('type','general')}   •   {msg['timestamp']}")
        self._msg_body_txt.configure(state="normal")
        self._msg_body_txt.delete("1.0","end")
        self._msg_body_txt.insert("1.0", msg["body"])
        self._msg_body_txt.configure(state="disabled")
        self._del_msg_btn.configure(state="normal")
        self._refresh_inbox()

    def _delete_selected_msg(self):
        if self._sel_msg and messagebox.askyesno("Delete", "Delete this message?"):
            messages_manager.delete_message(self._sel_msg["id"], self.app.username)
            self._sel_msg = None
            self._msg_subject_lbl.configure(text="No message selected", fg=SUBTEXT)
            self._msg_body_txt.configure(state="normal")
            self._msg_body_txt.delete("1.0","end")
            self._msg_body_txt.configure(state="disabled")
            self._del_msg_btn.configure(state="disabled")
            self._refresh_inbox()

    def _send_report(self):
        subject = self._report_subject.get().strip()
        body    = self._report_body.get("1.0","end").strip()
        if not subject:
            self._report_err.configure(text="⚠  Please enter a subject."); return
        if not body:
            self._report_err.configure(text="⚠  Please enter a message."); return
        messages_manager.send_report(self.app.username, subject, body, self._report_cat.get())
        self._report_err.configure(text="", fg=SUCCESS)
        self._report_subject.delete(0, "end")
        self._report_body.delete("1.0", "end")
        messagebox.showinfo("Sent", "Your report has been sent to the admin!")
        self._refresh_my_reports()

    def _refresh_my_reports(self):
        for w in self._my_reports_inner.winfo_children(): w.destroy()
        mine = [r for r in messages_manager.get_reports() if r["from_user"]==self.app.username]
        if not mine:
            tk.Label(self._my_reports_inner, text="No reports sent yet.",
                     font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=10).pack()
            return
        cat_icons = {"suggestion":"💡","bug":"🐛","feedback":"⭐","other":"📌"}
        for r in mine:
            row = tk.Frame(self._my_reports_inner, bg=CARD,
                           highlightthickness=1, highlightbackground=BORDER)
            row.pack(fill="x", padx=2, pady=2)
            tk.Label(row, text=f"  {cat_icons.get(r['category'],'📌')}  {r['subject']}",
                     font=self.app.f_body, bg=CARD, fg=TEXT, anchor="w").pack(anchor="w", padx=4, pady=(6,0))
            tk.Label(row, text=f"  {r['timestamp']}  •  {r['category']}",
                     font=self.app.f_lbl, bg=CARD, fg=SUBTEXT, anchor="w").pack(anchor="w", padx=4)
            if r.get("reply"):
                reply_box = tk.Frame(row, bg=PANEL,
                                     highlightthickness=1, highlightbackground=SUCCESS)
                reply_box.pack(fill="x", padx=6, pady=(4,6))
                tk.Label(reply_box, text=f"  💬 Admin Reply:  {r['reply']}",
                         font=self.app.f_body, bg=PANEL, fg=SUCCESS,
                         anchor="w", wraplength=600, justify="left", padx=8, pady=4).pack(fill="x")
            else:
                tk.Label(row, text="  Awaiting admin response…",
                         font=self.app.f_lbl, bg=CARD, fg=SUBTEXT, anchor="w",
                         pady=4).pack(anchor="w", padx=4)

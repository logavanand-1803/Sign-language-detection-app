"""Messages page (admin): broadcast/direct messages and user reports."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox
from tkinter import ttk

from slds.config import ACCENT, ACCENT2, BG, BORDER, CARD, PANEL, SUBTEXT, SUCCESS, TEXT
from slds.managers.auth import auth_manager
from slds.managers.messages import messages_manager
from slds.pages.base import Base


class AdminMessagesPage(Base):
    """
    Two tabs:
      1. Compose — send announcements / alerts to user(s) or ALL
      2. Reports — read user reports and reply
    """

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self._sel_report = None
        self._build()

    def _build(self):
        self._hdr("📨  Messages & Reports",
                  "Send announcements to users. Read and reply to user reports.")

        body = tk.Frame(self, bg=BG, padx=24, pady=8); body.pack(fill="both", expand=True)

        tab_row = tk.Frame(body, bg=BG); tab_row.pack(fill="x", pady=(0,10))
        self._tab_var = tk.StringVar(value="compose")
        self._tab_frames = {}
        self._tab_btns = {}
        self._compose_panel = tk.Frame(body, bg=BG)
        self._reports_panel = tk.Frame(body, bg=BG)
        self._tab_frames = {"compose": self._compose_panel, "reports": self._reports_panel}

        for tab_key, tab_lbl in [("compose","✉  Compose Message"), ("reports","📋  User Reports")]:
            b = tk.Button(tab_row, text=tab_lbl, font=self.app.f_body,
                          bg=CARD, fg=SUBTEXT, relief="flat", cursor="hand2",
                          padx=18, pady=7,
                          command=lambda k=tab_key: self._switch_tab(k))
            b.pack(side="left", padx=(0,4))
            self._tab_btns[tab_key] = b

        self._unread_reports_badge = tk.Label(tab_row, text="",
                                               font=self.app.f_lbl, bg=ACCENT2, fg="#fff", padx=6, pady=2)
        self._unread_reports_badge.pack(side="left")

        self._build_compose_panel()
        self._build_reports_panel()
        self._switch_tab("compose")

    def _switch_tab(self, key):
        self._tab_var.set(key)
        for k, f in self._tab_frames.items():
            if k == key: f.pack(fill="both", expand=True)
            else: f.pack_forget()
        for k, b in self._tab_btns.items():
            b.configure(bg=CARD if k==key else BG,
                        fg=ACCENT2 if k==key else SUBTEXT)
        if key == "reports": self._refresh_reports()
        n = messages_manager.unread_reports_count()
        if n > 0:
            self._unread_reports_badge.configure(text=f" {n} unread ")
            self._unread_reports_badge.pack(side="left", padx=4)
        else:
            self._unread_reports_badge.pack_forget()

    def _build_compose_panel(self):
        p = self._compose_panel

        # Compose form
        form = self._card(p); form.pack(fill="x", pady=(0,10))
        tk.Label(form, text="  New Message to User(s)",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        fi = tk.Frame(form, bg=CARD, padx=20, pady=14); fi.pack(fill="x")

        # To field
        to_row = tk.Frame(fi, bg=CARD); to_row.pack(fill="x", pady=(0,8))
        tk.Label(to_row, text="Send To:", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT, width=10, anchor="w").pack(side="left")
        self._msg_to = tk.StringVar(value="ALL")
        self._to_optmenu = ttk.Combobox(to_row, textvariable=self._msg_to, width=22,
                                         font=self.app.f_body, state="readonly")
        self._to_optmenu.pack(side="left", padx=(0,8))
        tk.Button(to_row, text="Refresh", font=self.app.f_lbl,
                  bg=BORDER, fg=TEXT, relief="flat", cursor="hand2", padx=8,
                  command=self._refresh_to_list).pack(side="left")
        self._refresh_to_list()

        # Message type
        type_row = tk.Frame(fi, bg=CARD); type_row.pack(fill="x", pady=(0,8))
        tk.Label(type_row, text="Type:", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT, width=10, anchor="w").pack(side="left")
        self._msg_type = tk.StringVar(value="announcement")
        for val, lbl in [("announcement","📢 Announcement"),
                          ("new_content","📚 New Content"),
                          ("alert","⚠ Alert"),
                          ("general","✉ General")]:
            tk.Radiobutton(type_row, text=lbl, variable=self._msg_type, value=val,
                           bg=CARD, fg=TEXT, selectcolor=ACCENT, activebackground=CARD,
                           font=self.app.f_lbl, cursor="hand2").pack(side="left", padx=(0,10))

        # Subject
        subj_row = tk.Frame(fi, bg=CARD); subj_row.pack(fill="x", pady=(0,8))
        tk.Label(subj_row, text="Subject:", font=self.app.f_lbl,
                 bg=CARD, fg=SUBTEXT, width=10, anchor="w").pack(side="left")
        self._msg_subject = tk.Entry(subj_row, bg=PANEL, fg=TEXT, font=self.app.f_body,
                                      relief="flat", insertbackground=ACCENT)
        self._msg_subject.pack(side="left", fill="x", expand=True, ipady=5)

        # Body
        tk.Label(fi, text="Message Body:", font=self.app.f_lbl, bg=CARD, fg=SUBTEXT, anchor="w").pack(anchor="w", pady=(4,4))
        self._msg_body = tk.Text(fi, bg=PANEL, fg=TEXT, font=self.app.f_body,
                                  relief="flat", height=7, wrap="word",
                                  insertbackground=ACCENT)
        self._msg_body.pack(fill="x", pady=(0,8))

        self._compose_err = tk.Label(fi, text="", font=self.app.f_lbl, bg=CARD, fg=ACCENT2)
        self._compose_err.pack(anchor="w")
        tk.Button(fi, text="  📤  Send Message  ", font=self.app.f_head,
                  bg=ACCENT2, fg="#fff", relief="flat", cursor="hand2",
                  padx=20, pady=8,
                  command=self._send_message).pack(anchor="w", pady=(6,0))

        # Sent messages log
        tk.Label(p, text="Recently Sent", font=self.app.f_head, bg=BG, fg=TEXT).pack(anchor="w", pady=(14,6))
        sent_card = self._card(p); sent_card.pack(fill="both", expand=True)
        tk.Label(sent_card, text="  Messages Sent by Admin",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        scroll_outer, self._sent_inner, _ = self._scrollable(sent_card, bg=CARD, show_scroll_btns=False)
        scroll_outer.pack(fill="both", expand=True, padx=2, pady=2)

    def _build_reports_panel(self):
        p = self._reports_panel
        two = tk.Frame(p, bg=BG); two.pack(fill="both", expand=True)

        # Left: report list
        left = tk.Frame(two, bg=BG, width=260); left.pack(side="left", fill="y"); left.pack_propagate(False)
        tk.Label(left, text="User Reports", font=self.app.f_head, bg=BG, fg=TEXT).pack(anchor="w", pady=(0,6))
        rpt_card = self._card(left); rpt_card.pack(fill="both", expand=True)
        tk.Label(rpt_card, text="  Reports / Suggestions",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        scroll_outer, self._rpt_list, _ = self._scrollable(rpt_card, bg=CARD, show_scroll_btns=False)
        scroll_outer.pack(fill="both", expand=True, padx=2, pady=2)

        # Right: report detail + reply
        right = tk.Frame(two, bg=BG); right.pack(side="left", fill="both", expand=True, padx=(14,0))
        tk.Label(right, text="Report Detail", font=self.app.f_head, bg=BG, fg=TEXT).pack(anchor="w", pady=(0,6))
        detail_card = self._card(right); detail_card.pack(fill="both", expand=True)
        tk.Label(detail_card, text="  Select a report",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        self._rpt_subject_lbl = tk.Label(detail_card, text="No report selected",
                                          font=self.app.f_head, bg=CARD, fg=SUBTEXT,
                                          anchor="w", padx=14, pady=8)
        self._rpt_subject_lbl.pack(fill="x")
        self._rpt_meta_lbl = tk.Label(detail_card, text="",
                                       font=self.app.f_lbl, bg=CARD, fg=SUBTEXT, anchor="w", padx=14)
        self._rpt_meta_lbl.pack(fill="x")
        tk.Frame(detail_card, bg=BORDER, height=1).pack(fill="x", padx=12, pady=4)
        self._rpt_body_txt = tk.Text(detail_card, bg=CARD, fg=TEXT, font=self.app.f_body,
                                      relief="flat", height=6, wrap="word", state="disabled",
                                      padx=14, pady=8)
        self._rpt_body_txt.pack(fill="x")
        tk.Label(detail_card, text="  Admin Reply:",
                 font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x", pady=(4,0))
        self._rpt_reply_txt = tk.Text(detail_card, bg=PANEL, fg=TEXT, font=self.app.f_body,
                                       relief="flat", height=3, wrap="word",
                                       insertbackground=ACCENT, padx=10, pady=8)
        self._rpt_reply_txt.pack(fill="x", padx=6, pady=4)
        btn_row = tk.Frame(detail_card, bg=CARD, pady=6); btn_row.pack(fill="x")
        self._reply_btn = tk.Button(btn_row, text="💬  Send Reply",
                                    font=self.app.f_lbl, bg=SUCCESS, fg=BG,
                                    relief="flat", cursor="hand2", padx=14, pady=4,
                                    command=self._send_reply, state="disabled")
        self._reply_btn.pack(side="left", padx=(12,6))
        self._del_rpt_btn = tk.Button(btn_row, text="🗑  Delete Report",
                                      font=self.app.f_lbl, bg=ACCENT2, fg="#fff",
                                      relief="flat", cursor="hand2", padx=14, pady=4,
                                      command=self._delete_report, state="disabled")
        self._del_rpt_btn.pack(side="left")

    def on_enter(self):
        self._refresh_to_list()
        self._refresh_sent()
        self._refresh_reports()
        n = messages_manager.unread_reports_count()
        if n > 0:
            self._unread_reports_badge.configure(text=f" {n} unread ")
            self._unread_reports_badge.pack(side="left", padx=4)

    def _refresh_to_list(self):
        users = ["ALL"] + [u for u,d in auth_manager.get_all_users() if d.get('role')=='user']
        self._to_optmenu['values'] = users
        if self._msg_to.get() not in users: self._msg_to.set("ALL")

    def _send_message(self):
        subject = self._msg_subject.get().strip()
        body    = self._msg_body.get("1.0","end").strip()
        to      = self._msg_to.get()
        if not subject:
            self._compose_err.configure(text="⚠  Please enter a subject."); return
        if not body:
            self._compose_err.configure(text="⚠  Please enter a message body."); return
        n = messages_manager.send_admin_message(self.app.username, to, subject, body, self._msg_type.get())
        self._compose_err.configure(text="", fg=ACCENT2)
        self._msg_subject.delete(0,"end"); self._msg_body.delete("1.0","end")
        target = "all users" if to=="ALL" else f'"{to}"'
        messagebox.showinfo("Sent", f"Message sent to {target}  ({n} recipient(s)).")
        self._refresh_sent()

    def _refresh_sent(self):
        for w in self._sent_inner.winfo_children(): w.destroy()
        msgs = messages_manager.get_all_inbox()
        if not msgs:
            tk.Label(self._sent_inner, text="No messages sent yet.",
                     font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=10).pack()
            return
        type_icons = {"announcement":"📢","new_content":"📚","alert":"⚠","general":"✉"}
        for m in msgs[:20]:
            row = tk.Frame(self._sent_inner, bg=CARD, pady=5,
                           highlightthickness=1, highlightbackground=BORDER)
            row.pack(fill="x", padx=2, pady=2)
            icon = type_icons.get(m.get("type",""), "✉")
            tk.Label(row, text=f"  {icon}  {m['subject'][:32]}",
                     font=self.app.f_body, bg=CARD, fg=TEXT, anchor="w").pack(anchor="w")
            tk.Label(row, text=f"  To: {m['to']}  •  {m['timestamp']}  •  {'✓ Read' if m['read'] else 'Unread'}",
                     font=self.app.f_lbl, bg=CARD, fg=SUBTEXT, anchor="w").pack(anchor="w")

    def _refresh_reports(self):
        for w in self._rpt_list.winfo_children(): w.destroy()
        reports = messages_manager.get_reports()
        if not reports:
            tk.Label(self._rpt_list, text="No reports yet.",
                     font=self.app.f_body, bg=CARD, fg=SUBTEXT, pady=10).pack()
            return
        cat_icons = {"suggestion":"💡","bug":"🐛","feedback":"⭐","other":"📌"}
        for r in reports:
            unread = not r.get("read_by_admin", False)
            bg2 = PANEL if unread else CARD
            row = tk.Frame(self._rpt_list, bg=bg2, pady=6, cursor="hand2",
                           highlightthickness=1,
                           highlightbackground=ACCENT2 if unread else BORDER)
            row.pack(fill="x", padx=2, pady=2)
            cat = r.get("category","other")
            tk.Label(row, text=f"  {cat_icons.get(cat,'📌')}",
                     font=("Segoe UI Emoji",12), bg=bg2).pack(side="left", padx=(4,6))
            inf = tk.Frame(row, bg=bg2); inf.pack(side="left", fill="x", expand=True)
            fg2 = ACCENT2 if unread else TEXT
            tk.Label(inf, text=r["subject"][:28],
                     font=tkfont.Font(family="Segoe UI",size=10,weight="bold") if unread else self.app.f_body,
                     bg=bg2, fg=fg2, anchor="w").pack(anchor="w")
            tk.Label(inf, text=f"From: {r['from_user']}  •  {r['timestamp']}",
                     font=self.app.f_lbl, bg=bg2, fg=SUBTEXT, anchor="w").pack(anchor="w")
            if r.get("reply"):
                tk.Label(inf, text="💬 Replied", font=self.app.f_lbl,
                         bg=bg2, fg=SUCCESS, anchor="w").pack(anchor="w")
            for w in [row]+list(row.winfo_children())+list(inf.winfo_children()):
                w.bind("<Button-1>", lambda e, rr=r: self._open_report(rr))

    def _open_report(self, r):
        self._sel_report = r
        messages_manager.mark_report_read(r["id"])
        self._rpt_subject_lbl.configure(text=r["subject"], fg=TEXT)
        self._rpt_meta_lbl.configure(
            text=f"From: {r['from_user']}  •  Category: {r.get('category','other')}  •  {r['timestamp']}")
        self._rpt_body_txt.configure(state="normal")
        self._rpt_body_txt.delete("1.0","end")
        self._rpt_body_txt.insert("1.0", r["body"])
        self._rpt_body_txt.configure(state="disabled")
        self._rpt_reply_txt.delete("1.0","end")
        if r.get("reply"):
            self._rpt_reply_txt.insert("1.0", r["reply"])
        self._reply_btn.configure(state="normal")
        self._del_rpt_btn.configure(state="normal")
        self._refresh_reports()

    def _send_reply(self):
        if not self._sel_report: return
        reply = self._rpt_reply_txt.get("1.0","end").strip()
        if not reply:
            messagebox.showwarning("Empty", "Please type a reply message."); return
        messages_manager.reply_report(self._sel_report["id"], reply)
        messagebox.showinfo("Sent", "Reply saved. User will see it in their Reports tab.")
        self._refresh_reports()

    def _delete_report(self):
        if not self._sel_report: return
        if messagebox.askyesno("Delete", "Delete this report permanently?"):
            messages_manager.delete_report(self._sel_report["id"])
            self._sel_report = None
            self._rpt_subject_lbl.configure(text="No report selected", fg=SUBTEXT)
            self._rpt_body_txt.configure(state="normal"); self._rpt_body_txt.delete("1.0","end")
            self._rpt_body_txt.configure(state="disabled")
            self._reply_btn.configure(state="disabled"); self._del_rpt_btn.configure(state="disabled")
            self._refresh_reports()

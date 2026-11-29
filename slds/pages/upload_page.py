"""Upload Images page (admin): import existing images into a class."""

import os
import threading

import tkinter as tk
from tkinter import messagebox
from tkinter import ttk

from slds.config import (
    ACCENT,
    ACCENT2,
    BG,
    BORDER,
    CARD,
    PANEL,
    SUBTEXT,
    SUCCESS,
    TEXT,
    WARNING,
    class_data_dir,
)
from slds.lazy import ImageTk_mod, Image_mod, cv2, load_cv2
from slds.pages.base import Base


class UploadPage(Base):
    def __init__(self, parent, app):
        super().__init__(parent, app); self._files = []; self._build()
        self.app.classes.subscribe(self._refresh_sel)

    def _build(self):
        self._hdr("📁  Upload Images", "Import images from disk and assign them to a sign class.")
        body = tk.Frame(self, bg=BG, padx=28, pady=10); body.pack(fill="both", expand=True)

        left = tk.Frame(body, bg=BG); left.pack(side="left", fill="both", expand=True, padx=(0,14))
        prev_card = self._card(left); prev_card.pack(fill="both", expand=True)
        tk.Label(prev_card, text="  Image Preview", font=self.app.f_badge,
                 bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        self.preview_frame = tk.Frame(prev_card, bg=CARD); self.preview_frame.pack(fill="both", expand=True, padx=6, pady=6)
        self.preview_lbl = tk.Label(self.preview_frame, bg=CARD,
            text="No images selected yet\n\nClick '📂 Browse Images' to pick files",
            fg=SUBTEXT, font=self.app.f_body, justify="center")
        self.preview_lbl.pack(expand=True)
        self.prev_status = tk.Label(prev_card, text="", bg=BORDER, fg=ACCENT, font=self.app.f_lbl, pady=3)
        self.prev_status.pack(fill="x")

        ctrl = tk.Frame(body, bg=BG, width=310); ctrl.pack(side="left", fill="y"); ctrl.pack_propagate(False)

        # Step 1
        s1 = self._card(ctrl); s1.pack(fill="x", pady=(0,8))
        tk.Label(s1, text="  Step 1 — Browse Images", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        s1f = tk.Frame(s1, bg=CARD, padx=8, pady=8); s1f.pack(fill="x")
        bb = self._btn(s1f, "Browse Images", self._browse, color=WARNING, width=26)
        bb.configure(fg=BG); bb.pack(fill="x", pady=(0,4))
        fb = self._btn(s1f, "Browse Folder", self._browse_folder, color=BORDER, width=26)
        fb.configure(fg=TEXT); fb.pack(fill="x", pady=(0,4))
        self.file_count_lbl = tk.Label(s1f, text="0 files selected", font=self.app.f_body, bg=CARD, fg=SUBTEXT)
        self.file_count_lbl.pack(anchor="w", pady=(4,0))
        self.file_list_txt = tk.Text(s1f, bg="#0A0C10", fg="#B0FFCC", font=self.app.f_mono,
                                      height=4, relief="flat", state="disabled")
        self.file_list_txt.pack(fill="x", pady=(4,0))
        cb = self._btn(s1f, "Clear Selection", self._clear, color=BORDER, width=26)
        cb.configure(fg=ACCENT2); cb.pack(fill="x", pady=(6,0))

        # Step 2 — class selector with scroll
        s2 = self._card(ctrl); s2.pack(fill="x", pady=(0,8))
        tk.Label(s2, text="  Step 2 — Assign to Class", font=self.app.f_badge,
                 bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        sel_outer, self.sel_inner, _ = self._scrollable(s2, bg=CARD, show_scroll_btns=False)
        sel_outer.pack(fill="x", padx=8, pady=4)
        self.sel_var = tk.IntVar(value=0)
        self._refresh_sel()

        # Step 3
        s3 = self._card(ctrl); s3.pack(fill="x", pady=(0,8))
        tk.Label(s3, text="  Step 3 — Import", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        s3f = tk.Frame(s3, bg=CARD, padx=8, pady=10); s3f.pack(fill="x")
        self.import_btn = tk.Button(s3f, text="IMPORT TO CLASS", command=self._import,
            bg=SUCCESS, fg="#000000", font=self.app.f_head, relief="flat", cursor="hand2", pady=10)
        self.import_btn.pack(fill="x")
        tk.Label(s3f, text="Copies images into data/ folder for training",
                 font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(pady=(6,0))

        pc = self._card(ctrl); pc.pack(fill="x", pady=(4,0))
        tk.Label(pc, text="  Progress", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        pi = tk.Frame(pc, bg=CARD, padx=10, pady=8); pi.pack(fill="x")
        self.prog_lbl = tk.Label(pi, text="—", font=self.app.f_body, bg=CARD, fg=TEXT); self.prog_lbl.pack(anchor="w")
        self.prog_bar = ttk.Progressbar(pi, length=220, mode="determinate"); self.prog_bar.pack(fill="x", pady=4)

    def on_enter(self): self._refresh_sel()

    def _refresh_sel(self):
        for w in self.sel_inner.winfo_children(): w.destroy()
        for idx, cls in enumerate(self.app.classes.classes):
            cnt = self.app.classes.img_count(idx)
            tk.Radiobutton(self.sel_inner, variable=self.sel_var, value=idx,
                           text=f"  {cls['name']}", bg=CARD, fg=TEXT, selectcolor=PANEL,
                           activebackground=CARD, font=self.app.f_body).pack(anchor="w")
            col = SUCCESS if cnt>=50 else (WARNING if cnt>0 else SUBTEXT)
            tk.Label(self.sel_inner, text=f"    {cnt} images", font=self.app.f_lbl, bg=CARD, fg=col).pack(anchor="w")

    def _browse(self):
        from tkinter import filedialog
        paths = filedialog.askopenfilenames(title="Select Images",
            filetypes=[("Image files","*.jpg *.jpeg *.png *.bmp *.webp *.tiff"),("All files","*.*")])
        if paths: self._files = list(paths); self._update_file_list()

    def _browse_folder(self):
        from tkinter import filedialog
        folder = filedialog.askdirectory(title="Select Image Folder")
        if not folder: return
        exts = {".jpg",".jpeg",".png",".bmp",".webp",".tiff"}
        found = [os.path.join(folder,f) for f in os.listdir(folder)
                 if os.path.splitext(f)[1].lower() in exts]
        if found: self._files = found; self._update_file_list()
        else: messagebox.showwarning("No Images", "No supported image files found in folder.")

    def _update_file_list(self):
        self.file_count_lbl.configure(text=f"{len(self._files)} files selected", fg=SUCCESS)
        self.file_list_txt.configure(state="normal")
        self.file_list_txt.delete("1.0","end")
        for fp in self._files[:20]: self.file_list_txt.insert("end", os.path.basename(fp)+"\n")
        if len(self._files)>20: self.file_list_txt.insert("end", f"... and {len(self._files)-20} more\n")
        self.file_list_txt.configure(state="disabled")
        load_cv2()
        try:
            img = Image_mod.open(self._files[0]).resize((280,200), Image_mod.LANCZOS)
            tk_img = ImageTk_mod.PhotoImage(image=img)
            self.preview_lbl.imgtk = tk_img
            self.preview_lbl.configure(image=tk_img, text="")
            self.prev_status.configure(text=f"Preview: {os.path.basename(self._files[0])}", fg=ACCENT)
        except Exception: pass

    def _clear(self):
        self._files = []; self.file_count_lbl.configure(text="0 files selected", fg=SUBTEXT)
        self.file_list_txt.configure(state="normal"); self.file_list_txt.delete("1.0","end")
        self.file_list_txt.configure(state="disabled")
        self.preview_lbl.configure(image="",
            text="No images selected yet\n\nClick '📂 Browse Images' to pick files")
        self.prev_status.configure(text=""); self.prog_lbl.configure(text="—"); self.prog_bar["value"]=0

    def _import(self):
        if not self._files: messagebox.showwarning("No Files","Please select images first."); return
        idx = self.sel_var.get()
        if idx >= len(self.app.classes.classes): messagebox.showwarning("No Class","Please select a class."); return
        self.import_btn.configure(state="disabled")
        threading.Thread(target=self._import_thread, args=(idx, list(self._files)), daemon=True).start()

    def _import_thread(self, class_idx, files):
        cls_name = self.app.classes.classes[class_idx]["name"]
        dest_dir = class_data_dir(cls_name); os.makedirs(dest_dir, exist_ok=True)
        existing = [f for f in os.listdir(dest_dir) if f.lower().endswith(('.jpg','.jpeg','.png'))]
        start_idx = len(existing); total = len(files); copied = errors = 0
        self.prog_lbl.configure(text=f'Importing into "{cls_name}"…', fg=TEXT)
        for i, src in enumerate(files):
            try:
                ext = os.path.splitext(src)[1].lower()
                if ext not in {".jpg",".jpeg",".png",".bmp",".webp",".tiff"}: errors+=1; continue
                load_cv2(); img = cv2.imread(src)
                if img is None: errors+=1; continue
                cv2.imwrite(os.path.join(dest_dir, f"{start_idx+copied}.jpg"), img)
                copied += 1
            except Exception: errors += 1
            self.prog_bar["value"] = int((i+1)/total*100)
            self.prog_lbl.configure(text=f'Importing… {i+1} / {total}', fg=TEXT)
        self.app.classes._notify(); self._refresh_sel()
        self.import_btn.configure(state="normal")
        msg = f'Imported {copied} images into "{cls_name}"'
        if errors: msg += f"  ({errors} skipped)"
        self.prog_lbl.configure(text=msg, fg=SUCCESS)
        if "dataset" in self.app.pages: self.app.after(0, self.app.pages["dataset"]._refresh_stats)
        self.prev_status.configure(text=f"Done! {copied} images added.", fg=SUCCESS)
        messagebox.showinfo("Import Complete", msg+"\n\nNow go to Step 2 -> Create Dataset.")

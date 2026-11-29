"""Create Dataset page (admin): extract MediaPipe landmarks into data.pickle."""

import os
import pickle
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
    DATA_DIR,
    DATA_PICKLE,
    PANEL,
    SUBTEXT,
    SUCCESS,
    TEXT,
    WARNING,
    class_data_dir,
)
from slds.lazy import cv2, load_cv2
from slds.vision import MP_FEAT_SIZE, extract_features, make_detector, run_detector_full
from slds.pages.base import Base


class DatasetPage(Base):
    def __init__(self, parent, app):
        super().__init__(parent, app); self._build()

    def _build(self):
        self._hdr("🗂  Create Dataset", "Extract MediaPipe landmarks from images → data.pickle")
        body = tk.Frame(self, bg=BG, padx=28, pady=8); body.pack(fill="both", expand=True)
        cols = tk.Frame(body, bg=BG); cols.pack(fill="both", expand=True)
        left  = tk.Frame(cols, bg=BG); left.pack(side="left", fill="both", expand=True, padx=(0,10))
        right = tk.Frame(cols, bg=BG, width=350); right.pack(side="left", fill="y"); right.pack_propagate(False)

        # Stats with scroll
        dc = self._card(left); dc.pack(fill="x", pady=(0,8))
        hdr_row = tk.Frame(dc, bg=BORDER); hdr_row.pack(fill="x")
        tk.Label(hdr_row, text="  Classes and Image Counts", font=self.app.f_badge,
                 bg=BORDER, fg=SUBTEXT, anchor="w").pack(side="left")
        tk.Button(hdr_row, text="Refresh", command=self._refresh_stats,
                  bg=BORDER, fg=TEXT, font=self.app.f_lbl, relief="flat", cursor="hand2",
                  padx=8).pack(side="right", pady=2, padx=4)
        self.stats_inner = tk.Frame(dc, bg=CARD, padx=10, pady=8); self.stats_inner.pack(fill="x")

        pf = self._card(left); pf.pack(fill="x", pady=(0,8))
        tk.Label(pf, text="  Data Folder", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        pfi = tk.Frame(pf, bg=CARD, padx=10, pady=6); pfi.pack(fill="x")
        self.path_lbl = tk.Label(pfi, text=os.path.abspath(DATA_DIR), font=self.app.f_lbl,
                                  bg=CARD, fg=ACCENT, anchor="w", wraplength=580); self.path_lbl.pack(fill="x")
        tk.Label(pfi, text="Images must be at: data/<ClassName>/*.jpg",
                 font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(anchor="w")
        self._console(left, height=8)

        # Actions
        ac = self._card(right); ac.pack(fill="x", pady=(0,8))
        tk.Label(ac, text="  Actions", font=self.app.f_badge, bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        af = tk.Frame(ac, bg=CARD, padx=10, pady=10); af.pack(fill="x")
        self.rb = tk.Button(af, text="PROCESS IMAGES", command=self._run,
            bg=ACCENT, fg="#000000", font=self.app.f_head, relief="flat", cursor="hand2", pady=10)
        self.rb.pack(fill="x", pady=(0,6))
        tk.Label(af, text="Extracts MediaPipe landmarks from all images",
                 font=self.app.f_lbl, bg=CARD, fg=SUBTEXT).pack(pady=(0,8))
        self.pg = ttk.Progressbar(af, mode="indeterminate", length=260); self.pg.pack(fill="x")

        lc = self._card(right); lc.pack(fill="x", pady=(0,8))
        tk.Label(lc, text="  Link Class to Folder", font=self.app.f_badge,
                 bg=BORDER, fg=SUBTEXT, anchor="w").pack(fill="x")
        lf = tk.Frame(lc, bg=CARD, padx=10, pady=10); lf.pack(fill="x")
        tk.Label(lf, text="Pick a folder and assign to a class:", font=self.app.f_lbl, bg=CARD, fg=TEXT).pack(anchor="w", pady=(0,6))
        self.link_var = tk.IntVar(value=0)
        # Scrollable link selector
        ls_outer, self.link_sel, _ = self._scrollable(lf, bg=CARD, show_scroll_btns=False)
        ls_outer.pack(fill="x", pady=(0,4))
        self._refresh_link_sel()
        tk.Button(lf, text="Browse Folder and Copy Images", command=self._link_folder,
                  bg=WARNING, fg="#000000", font=self.app.f_body, relief="flat", cursor="hand2", pady=6).pack(fill="x", pady=(8,0))
        self.link_status = tk.Label(lf, text="", font=self.app.f_lbl, bg=CARD, fg=SUCCESS)
        self.link_status.pack(anchor="w", pady=(4,0))

    def on_enter(self):
        self._refresh_stats(); self._refresh_link_sel()
        self.path_lbl.configure(text=os.path.abspath(DATA_DIR))

    def _refresh_link_sel(self):
        for w in self.link_sel.winfo_children(): w.destroy()
        for i, cls in enumerate(self.app.classes.classes):
            tk.Radiobutton(self.link_sel, variable=self.link_var, value=i,
                           text=cls["name"], bg=CARD, fg=TEXT, selectcolor=PANEL,
                           activebackground=CARD, font=self.app.f_body).pack(anchor="w")

    def _link_folder(self):
        from tkinter import filedialog
        folder = filedialog.askdirectory(title="Select folder of images for this class")
        if not folder: return
        idx = self.link_var.get()
        if idx >= len(self.app.classes.classes): messagebox.showwarning("No Class","Select a class first."); return
        cls_name = self.app.classes.classes[idx]["name"]
        threading.Thread(target=self._link_thread, args=(folder, cls_name), daemon=True).start()

    def _link_thread(self, src_folder, cls_name):
        load_cv2(); VALID = {".jpg",".jpeg",".png",".bmp",".webp",".tiff"}
        dest_dir = class_data_dir(cls_name); os.makedirs(dest_dir, exist_ok=True)
        files = [f for f in os.listdir(src_folder) if os.path.splitext(f)[1].lower() in VALID]
        if not files: self.link_status.configure(text="No image files found!", fg=ACCENT2); return
        existing = sum(1 for f in os.listdir(dest_dir) if os.path.splitext(f)[1].lower() in VALID)
        copied = errors = 0
        self.link_status.configure(text=f"Copying {len(files)} images…", fg=WARNING)
        for i, fn in enumerate(files):
            try:
                img = cv2.imread(os.path.join(src_folder, fn))
                if img is None: errors+=1; continue
                cv2.imwrite(os.path.join(dest_dir, f"{existing+copied}.jpg"), img); copied+=1
            except Exception: errors+=1
            if i%30==0: self.link_status.configure(text=f"Copying {i+1}/{len(files)}", fg=WARNING)
        self.app.classes._notify(); self._refresh_stats(); self._refresh_link_sel()
        msg = f"Copied {copied} images to {cls_name}"
        if errors: msg += f" ({errors} failed)"
        self.link_status.configure(text=msg, fg=SUCCESS)
        self.app.log(msg, "success"); self.app.log("  Saved: "+os.path.abspath(dest_dir), "info")

    def _refresh_stats(self):
        for w in self.stats_inner.winfo_children(): w.destroy()
        total = 0
        for i, cls in enumerate(self.app.classes.classes):
            cnt = self.app.classes.img_count(i); total += cnt
            col = SUCCESS if cnt>=50 else (WARNING if cnt>0 else ACCENT2)
            row = tk.Frame(self.stats_inner, bg=CARD); row.pack(fill="x", pady=3)
            tk.Label(row, text=f" {i} ", font=self.app.f_badge, bg=cls["color"], fg=BG, padx=4).pack(side="left")
            tk.Label(row, text=f"  {cls['name']}", font=self.app.f_body, bg=CARD, fg=TEXT, anchor="w", width=10).pack(side="left")
            tk.Label(row, text=f"{cnt} imgs", font=self.app.f_body, bg=CARD, fg=col, width=8).pack(side="left")
            tk.Button(row, text="Browse Folder",
                      command=lambda idx=i: self._browse_for_class(idx),
                      bg=WARNING, fg="#000000", font=self.app.f_lbl, relief="flat",
                      cursor="hand2", padx=6, pady=2).pack(side="left", padx=4)
            folder_path = class_data_dir(cls["name"]); exists = os.path.isdir(folder_path)
            tk.Label(row, text="OK" if exists and cnt>0 else "No folder",
                     font=self.app.f_lbl, bg=CARD,
                     fg=SUCCESS if exists and cnt>0 else SUBTEXT).pack(side="left")
        tk.Frame(self.stats_inner, bg=BORDER, height=1).pack(fill="x", pady=6)
        st = f"Total: {total} images" + (" — ready!" if total>0 else " — add images using Browse Folder buttons")
        tk.Label(self.stats_inner, text=st, font=self.app.f_badge, bg=CARD,
                 fg=SUBTEXT if total==0 else SUCCESS).pack(anchor="w")

    def _browse_for_class(self, class_idx):
        from tkinter import filedialog
        cls_name = self.app.classes.classes[class_idx]["name"]
        folder = filedialog.askdirectory(title=f"Select folder for class: {cls_name}")
        if not folder: return
        self.link_status.configure(text=f"Copying images for {cls_name}…", fg=WARNING)
        threading.Thread(target=self._link_thread, args=(folder, cls_name), daemon=True).start()

    def _run(self):
        self._refresh_stats()
        has_images = any(self.app.classes.img_count(i)>0 for i in range(len(self.app.classes.classes)))
        if not has_images:
            expected = [f"  {c['name']}  ->  {os.path.abspath(class_data_dir(c['name']))}" for c in self.app.classes.classes]
            messagebox.showwarning("No Images Found",
                "No images found!\n\nUse Browse Folder button next to each class.\n\nExpected:\n"+"\n".join(expected))
            return
        self.rb.configure(state="disabled"); self.pg.start(10)
        threading.Thread(target=self._thread, daemon=True).start()

    def _thread(self):
        try:
            load_cv2(); VALID={".jpg",".jpeg",".png",".bmp",".webp"}
            data=[]; labels=[]; skipped=no_hand=0
            classes=self.app.classes.classes
            self.app.log(f"MediaPipe extraction — {len(classes)} classes", "accent")
            detector = make_detector(None, static_mode=True, max_hands=2, confidence=0.3)
            for idx, cls in enumerate(classes):
                cls_name=cls["name"]; dp=class_data_dir(cls_name); label=str(idx)
                dp_legacy=os.path.join(DATA_DIR, str(idx))
                if not os.path.isdir(dp) and os.path.isdir(dp_legacy): dp=dp_legacy
                if not os.path.isdir(dp):
                    self.app.log(f"  [{idx}] {cls_name} — no folder at: {os.path.abspath(dp)}", "warning"); continue
                files=[f for f in os.listdir(dp) if os.path.splitext(f)[1].lower() in VALID]
                self.app.log(f"  [{idx}] {cls_name} — {len(files)} images", "info")
                if not files: self.app.log("    SKIP — no images", "warning"); continue
                ok_count=0
                for fn in files:
                    img=cv2.imread(os.path.join(dp,fn))
                    if img is None: skipped+=1; continue
                    hand_lms, h_labels, _ = run_detector_full(detector, img)
                    if not hand_lms: no_hand+=1; continue
                    feat=extract_features(hand_lms, h_labels); data.append(feat); labels.append(label); ok_count+=1
                self.app.log(f"    OK {ok_count}/{len(files)} hands detected", "success")
            detector.close()
            if not data: self.app.log("No hands detected in any image!", "error"); return
            with open(DATA_PICKLE,"wb") as f:
                pickle.dump({"data":data,"labels":labels,"feat_size":MP_FEAT_SIZE,"method":"mediapipe"},f)
            self.app.log(f"OK {len(data)} samples saved", "success")
            self.app.log("Saved: "+os.path.abspath(DATA_PICKLE), "accent")
            self.app.log("Now go to Step 3 -> Train Model", "accent")
        except Exception as e:
            import traceback; self.app.log("Error: "+str(e),"error"); self.app.log(traceback.format_exc(),"error")
        finally:
            self.pg.stop(); self.rb.configure(state="normal")

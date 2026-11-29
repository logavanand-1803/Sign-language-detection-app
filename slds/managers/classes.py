"""Sign-class list (names, colours, order) saved to classes.json, plus image counting."""

import json
import os

from slds.config import BADGE_COLORS, CLASSES_FILE, DATA_DIR, class_data_dir


class ClassManager:
    def __init__(self):
        self.classes = []; self._obs = []; self._load()

    def _load(self):
        if os.path.exists(CLASSES_FILE):
            try: self.classes = json.load(open(CLASSES_FILE)); return
            except Exception: pass
        self.classes = [
            {"id":0,"name":"Hello","color":BADGE_COLORS[0]},
            {"id":1,"name":"Yes",  "color":BADGE_COLORS[1]},
            {"id":2,"name":"No",   "color":BADGE_COLORS[2]}]
        self._save()

    def _save(self):
        with open(CLASSES_FILE,'w') as f: json.dump(self.classes, f, indent=2)

    def add(self, name):
        name=name.strip()
        if not name: return False
        nid=max((c["id"] for c in self.classes), default=-1)+1
        self.classes.append({"id":nid,"name":name,"color":BADGE_COLORS[nid%len(BADGE_COLORS)]})
        self._save(); self._notify(); return True

    def rename(self, cid, name):
        name=name.strip()
        if not name: return False
        for c in self.classes:
            if c["id"]==cid: c["name"]=name; self._save(); self._notify(); return True
        return False

    def remove(self, cid):
        self.classes=[c for c in self.classes if c["id"]!=cid]
        self._save(); self._notify()

    def reorder(self, fi, ti):
        item=self.classes.pop(fi); self.classes.insert(ti,item)
        self._save(); self._notify()

    def labels_dict(self):
        return {i:c["name"] for i,c in enumerate(self.classes)}

    def img_count(self, idx):
        if idx >= len(self.classes): return 0
        EXTS = ('.jpg', '.jpeg', '.png', '.bmp', '.webp')
        p = class_data_dir(self.classes[idx]['name'])
        # Always use the named folder if it exists — even if empty
        # Do NOT fall back to legacy numeric folder when named folder exists,
        # otherwise old numeric folders (data/5/) falsely inflate the count
        if os.path.isdir(p):
            return sum(1 for f in os.listdir(p) if f.lower().endswith(EXTS))
        # Only check legacy numeric folder if named folder does not exist at all
        p2 = os.path.join(DATA_DIR, str(idx))
        if os.path.isdir(p2):
            return sum(1 for f in os.listdir(p2) if f.lower().endswith(EXTS))
        return 0

    def subscribe(self,fn):   self._obs.append(fn)
    def _notify(self):
        for fn in self._obs:
            try: fn()
            except Exception: pass

"""Paths, UI colour palette, FPS presets and small path helpers shared by every module."""

import os


DATA_DIR          = './data'
DATA_PICKLE       = './data.pickle'
MODEL_FILE        = './model.p'
CLASSES_FILE      = './classes.json'
USERS_FILE        = './users.json'

# ── Built-in admin account ────────────────────────────────────────────────────
# Set SLDS_ADMIN_USER / SLDS_ADMIN_PASS in your environment so real credentials
# are never committed to GitHub. The defaults below are for local testing only.
ADMIN_USER = os.environ.get("SLDS_ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("SLDS_ADMIN_PASS", "ChangeMe123!")
LEARN_DIR         = './learn_content'
MESSAGES_FILE     = './messages.json'
SETTINGS_FILE     = './settings.json'
GOOGLE_CREDS_FILE = './google_credentials.json'

# FPS presets: label -> (target_fps, sleep_sec, ui_tick_ms)
FPS_PRESETS = {
    "Very Low  (5 fps)  — Oldest PC":   (5,  0.200, 200),
    "Low  (10 fps)  — Low-End PC":      (10, 0.100, 100),
    "Medium  (15 fps)  — Mid-Range":    (15, 0.067,  67),
    "Smooth  (20 fps)  — Good PC":      (20, 0.050,  50),
    "High  (24 fps)  — Gaming PC":      (24, 0.042,  42),
    "Max  (30 fps)  — High-End":        (30, 0.033,  33),
}
DEFAULT_FPS_LABEL = "Medium  (15 fps)  — Mid-Range"

BG      = "#0D0F14"; PANEL   = "#161922"; CARD    = "#1E2230"
ACCENT  = "#00E5FF"; ACCENT2 = "#FF4081"; SUCCESS = "#00E676"
WARNING = "#FFD740"; TEXT    = "#E8ECF0"; SUBTEXT = "#7A8499"
BORDER  = "#2A3045"; PURPLE  = "#A78BFA"
BADGE_COLORS = ["#00E5FF","#FF4081","#00E676","#FFD740","#A78BFA",
                "#FF9800","#E91E63","#00BCD4","#8BC34A","#F44336"]

def folder_name(class_name):
    import re as _re
    safe = _re.sub(r'[^\w\-]', '_', class_name.strip())
    return (_re.sub(r'_+','_',safe).strip('_') or 'class')

def class_data_dir(class_name):
    return os.path.join(DATA_DIR, folder_name(class_name))

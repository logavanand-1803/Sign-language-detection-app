"""Per-user settings (FPS preset, camera flip, confidence...) saved to settings.json."""

import json
import os

from slds.config import DEFAULT_FPS_LABEL, FPS_PRESETS, SETTINGS_FILE


class SettingsManager:
    """Persists per-user settings to settings.json."""
    def __init__(self):
        self._data = {}
        self._load()

    def _load(self):
        if os.path.exists(SETTINGS_FILE):
            try: self._data = json.load(open(SETTINGS_FILE)); return
            except Exception: pass
        self._data = {}; self._save()

    def _save(self):
        with open(SETTINGS_FILE, 'w') as f: json.dump(self._data, f, indent=2)

    def get(self, username, key, default=None):
        return self._data.get(username, {}).get(key, default)

    def set(self, username, key, value):
        if username not in self._data: self._data[username] = {}
        self._data[username][key] = value
        self._save()

    def get_fps_label(self, username):
        return self.get(username, 'fps_label', DEFAULT_FPS_LABEL)

    def get_fps_sleep(self, username):
        label = self.get_fps_label(username)
        return FPS_PRESETS.get(label, FPS_PRESETS[DEFAULT_FPS_LABEL])[1]

    def get_ui_tick_ms(self, username):
        label = self.get_fps_label(username)
        return FPS_PRESETS.get(label, FPS_PRESETS[DEFAULT_FPS_LABEL])[2]

    def get_flip(self, username):
        return bool(self.get(username, 'flip_camera', False))

    def get_confidence(self, username):
        return float(self.get(username, 'confidence', 0.5))

    def get_skeleton(self, username):
        """Show MediaPipe hand landmark skeleton overlay on camera feed."""
        return bool(self.get(username, 'show_skeleton', True))

    def get_word_builder(self, username):
        """Enable the word/sentence builder in the Detect page."""
        return bool(self.get(username, 'word_builder', True))

    def get_word_hold_frames(self, username):
        """Frames a sign must be held before it is confirmed into the word builder."""
        return int(self.get(username, 'word_hold_frames', 8))


settings_manager = SettingsManager()

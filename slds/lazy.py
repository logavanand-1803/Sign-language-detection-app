"""Lazy loaders for the heavy libraries (OpenCV, NumPy, Pillow, scikit-learn).

The original single-file app imported these on first use so the login window
opens quickly. These small proxy objects keep that behaviour: nothing is
imported until you actually touch an attribute (for example ``cv2.imread``).
"""
import importlib


class _LazyModule:
    def __init__(self, name):
        self._name = name
        self._mod = None

    def _get(self):
        if self._mod is None:
            self._mod = importlib.import_module(self._name)
        return self._mod

    def __getattr__(self, attr):
        return getattr(self._get(), attr)


cv2 = _LazyModule("cv2")
np_mod = _LazyModule("numpy")
Image_mod = _LazyModule("PIL.Image")
ImageTk_mod = _LazyModule("PIL.ImageTk")


def load_cv2():
    """Import OpenCV, NumPy and Pillow right now (fails early if one is missing)."""
    cv2._get(); np_mod._get(); Image_mod._get(); ImageTk_mod._get()


def load_sklearn():
    """Import scikit-learn right now (fails early if it is missing)."""
    importlib.import_module("sklearn.ensemble")
    importlib.import_module("sklearn.model_selection")
    importlib.import_module("sklearn.metrics")


def RandomForestClassifier(*args, **kwargs):
    from sklearn.ensemble import RandomForestClassifier as _RFC
    return _RFC(*args, **kwargs)


def train_test_split(*args, **kwargs):
    from sklearn.model_selection import train_test_split as _tts
    return _tts(*args, **kwargs)


def accuracy_score(*args, **kwargs):
    from sklearn.metrics import accuracy_score as _acc
    return _acc(*args, **kwargs)


def classification_report(*args, **kwargs):
    from sklearn.metrics import classification_report as _cr
    return _cr(*args, **kwargs)

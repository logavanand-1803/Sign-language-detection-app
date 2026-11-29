"""MediaPipe hand-landmark helpers: detector setup, feature extraction, drawing.

The 84-number feature vector (2 hands x 21 landmarks x x/y) is what the
Random Forest classifier is trained on. ``hog_features`` is an old fallback
that the app no longer uses."""

from slds.lazy import cv2, load_cv2


MP_FEAT_SIZE = 84          # 2 hands × 21 landmarks × 2 coords
FEATURE_LEN  = 84
HOG_FEAT_SIZE = 84
HOG_IMG_SIZE  = 64

def make_detector(model_path=None, static_mode=True, max_hands=2, confidence=0.5):
    import mediapipe as _mp
    return _mp.solutions.hands.Hands(
        static_image_mode=static_mode, max_num_hands=max_hands,
        min_detection_confidence=confidence, min_tracking_confidence=0.5)

def ensure_model(log_fn=None):
    if log_fn: log_fn("mp.solutions.hands ready — no download needed.", "success")
    return "solutions_hands"

def run_detector(detector, bgr_frame):
    rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
    rgb.flags.writeable = False
    results = detector.process(rgb)
    rgb.flags.writeable = True
    if results.multi_hand_landmarks: return results.multi_hand_landmarks
    return []

def run_detector_full(detector, bgr_frame):
    """Returns (landmarks_list, handedness_list, hand_count_str).
    handedness_list: list of 'Left' / 'Right' strings per hand detected.
    hand_count_str:  'Left', 'Right', or 'Both Hands' for the UI label.
    """
    rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)
    rgb.flags.writeable = False
    results = detector.process(rgb)
    rgb.flags.writeable = True
    if not results.multi_hand_landmarks:
        return [], [], ""
    lms  = results.multi_hand_landmarks
    hand_labels = []
    if results.multi_handedness:
        for h in results.multi_handedness:
            hand_labels.append(h.classification[0].label)   # 'Left' or 'Right'
    else:
        hand_labels = ["Right"] * len(lms)
    unique = set(hand_labels)
    if len(unique) == 2:
        count_str = "Both Hands"
    elif unique == {"Left"}:
        count_str = "Left Hand"
    else:
        count_str = "Right Hand"
    return lms, hand_labels, count_str

def extract_features(hand_landmarks, hand_labels=None):
    """
    Normalise landmarks -> 84-float feature vector.
    If hand_labels provided, sorts Right hand first then Left for consistency
    between training (static) and detection (tracking) modes.
    Without sorting, hand order can flip between frames causing wrong predictions.
    """
    if hand_labels and len(hand_labels) == len(hand_landmarks) and len(hand_landmarks) > 1:
        # Sort: Right hand first, Left second — consistent order always
        paired = sorted(zip(hand_labels, hand_landmarks),
                        key=lambda x: (0 if x[0] == "Right" else 1))
        ordered = [lm for _, lm in paired]
    else:
        ordered = list(hand_landmarks)
    feat = []
    for hand in ordered[:2]:
        lms = hand.landmark
        xs  = [lm.x for lm in lms]; ys = [lm.y for lm in lms]
        xm, ym = min(xs), min(ys)
        for lm in lms:
            feat.append(lm.x - xm); feat.append(lm.y - ym)
    feat += [0.0] * (MP_FEAT_SIZE - len(feat))
    return feat[:MP_FEAT_SIZE]

def draw_skeleton(bgr_frame, hand_landmarks, hand_labels=None):
    """Draw hand skeleton. If hand_labels provided, colour-code Left (green) vs Right (cyan)."""
    import mediapipe as _mp
    draw  = _mp.solutions.drawing_utils
    style = _mp.solutions.drawing_styles
    for i, hand in enumerate(hand_landmarks):
        if hand_labels and i < len(hand_labels):
            # Left = green (#00E676), Right = cyan (#00E5FF)
            color = (0, 230, 118) if hand_labels[i] == "Left" else (255, 229, 0)
            lm_style = draw.DrawingSpec(color=color, thickness=2, circle_radius=3)
            cn_style = draw.DrawingSpec(color=color, thickness=2)
            draw.draw_landmarks(bgr_frame, hand, _mp.solutions.hands.HAND_CONNECTIONS,
                                lm_style, cn_style)
        else:
            draw.draw_landmarks(bgr_frame, hand, _mp.solutions.hands.HAND_CONNECTIONS,
                style.get_default_hand_landmarks_style(),
                style.get_default_hand_connections_style())

def hand_bbox(bgr_frame, hand_landmarks):
    H, W = bgr_frame.shape[:2]
    xs = [lm.x for hand in hand_landmarks for lm in hand.landmark]
    ys = [lm.y for hand in hand_landmarks for lm in hand.landmark]
    x1 = max(0, int(min(xs)*W)-20); y1 = max(0, int(min(ys)*H)-20)
    x2 = min(W, int(max(xs)*W)+20); y2 = min(H, int(max(ys)*H)+20)
    return x1, y1, x2, y2

def load_mp(): load_cv2()
def get_feat_size(): return MP_FEAT_SIZE

# ─── HOG fallback ─────────────────────────────────────────────────────────────
def hog_features(gray_64):
    try:
        from skimage.feature import hog as sk_hog
        return sk_hog(gray_64, orientations=9, pixels_per_cell=(8,8),
                      cells_per_block=(2,2), transform_sqrt=True, feature_vector=True).astype('float32')
    except ImportError:
        pass
    import numpy as _np
    img = gray_64.astype(_np.float32)
    gx = cv2.Sobel(img, cv2.CV_32F,1,0,ksize=1); gy = cv2.Sobel(img,cv2.CV_32F,0,1,ksize=1)
    mag, ang = cv2.cartToPolar(gx, gy, angleInDegrees=True); ang = ang % 180
    cell, bins, size = 8, 9, 64; n = size // cell
    cells = _np.zeros((n,n,bins), _np.float32)
    for i in range(n):
        for j in range(n):
            m=mag[i*cell:(i+1)*cell, j*cell:(j+1)*cell]
            a=ang[i*cell:(i+1)*cell, j*cell:(j+1)*cell]
            for b in range(bins):
                cells[i,j,b]=float(m[(a>=b*20)&(a<(b+1)*20)].sum())
    feat = []
    for i in range(n-1):
        for j in range(n-1):
            blk=cells[i:i+2,j:j+2].ravel(); norm=float(_np.sqrt((blk**2).sum())+1e-6)
            feat.extend((blk/norm).tolist())
    return _np.array(feat, _np.float32)

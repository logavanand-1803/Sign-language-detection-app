# 🤟 Sign Language Detector Studio

A desktop app that **learns sign language gestures from your webcam and recognises them live**.
You teach it a few signs (like *Hello*, *Yes*, *No*), train a small machine-learning model with one click,
and then the app tells you which sign you are showing in real time.

I built this as a learning-friendly, all-in-one studio: it covers the whole journey from collecting pictures
to training a model to using it, with separate screens for **admins** (who build the models) and **users**
(who learn and practise).

---

## ✨ What it can do

**For admins (the "Studio")**
- **Class Manager** – create, rename, re-order and delete sign classes
- **Collect Images** – capture training pictures straight from the webcam
- **Upload Images** – import pictures you already have (single files or a whole folder)
- **Create Dataset** – turn the pictures into hand-landmark data using MediaPipe
- **Train Model** – train a Random Forest classifier and see its accuracy
- **Live Detection** – test the model in real time
- **Learning Content** – add reference pictures and descriptions for learners
- **Messages** – send announcements to users and read their feedback/reports
- **User Management** – enable, disable or delete user accounts

**For users**
- **Learning** – flashcard-style gallery of every sign
- **Live Detection** – show a sign to the camera and see what it is (left / right / both hands are shown)
- **Inbox** – read messages from the admin and send feedback
- **Settings** – pick a frame-rate preset for slower PCs, flip the camera, show/hide the hand skeleton

---

## 🧠 How it works (in plain words)

1. **MediaPipe** finds your hand(s) in a picture and gives 21 key points per hand.
2. Those points are turned into **84 numbers** (2 hands × 21 points × x/y).
3. A **Random Forest** (scikit-learn) learns which numbers belong to which sign.
4. In live mode, every camera frame goes through the same steps and the model names the sign.

It recognises **single-frame (static) signs**. Signs that need movement are not supported in this version.

---

## 📁 Project structure

```
sign_language_studio/
├── main.py                  # start here:  python main.py
├── requirements.txt
├── README.md
├── KNOWN_ISSUES.md          # honest list of bugs and limitations
└── slds/
    ├── config.py            # file paths, colours, FPS presets
    ├── lazy.py              # loads OpenCV / NumPy / scikit-learn only when needed
    ├── vision.py            # MediaPipe + feature extraction helpers
    ├── google_oauth.py      # optional Google sign-in helpers (not wired in yet)
    ├── managers/            # data and logic (no screens)
    │   ├── auth.py          #   accounts, login, passwords
    │   ├── classes.py       #   sign classes
    │   ├── settings.py      #   per-user settings
    │   └── messages.py      #   inbox + reports
    ├── windows/             # login and registration windows
    ├── pages/               # one file per screen (collect, train, detect, ...)
    └── apps/                # admin_app.py and user_app.py main windows
```

---

## 🚀 Setup guide

### 1. What you need
- **Python 3.10 – 3.12** (tested on 3.12)
- A **webcam**
- **Tkinter** (comes with Python on Windows and macOS; on Linux install it, see below)

### 2. Get the code
```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
```

### 3. Create a virtual environment (recommended)
```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Windows (cmd)
.venv\Scripts\activate.bat
# macOS / Linux
source .venv/bin/activate
```

### 4. Install the libraries
```bash
pip install -r requirements.txt
```
> **Linux only:** if you see `No module named 'tkinter'`, run `sudo apt install python3-tk`.

### 5. Choose your admin login (important)
The built-in admin account is read from environment variables so that no password lives in the code.
If you skip this step, the defaults are **`admin` / `ChangeMe123!`** – fine for a quick try, but change them for real use.

```bash
# Windows (PowerShell)
$env:SLDS_ADMIN_USER = "myadmin"
$env:SLDS_ADMIN_PASS = "a-strong-password"

# Windows (cmd)
set SLDS_ADMIN_USER=myadmin
set SLDS_ADMIN_PASS=a-strong-password

# macOS / Linux
export SLDS_ADMIN_USER=myadmin
export SLDS_ADMIN_PASS=a-strong-password
```

### 6. Run it
Always start from the project folder (the app stores its files in the folder you run it from):
```bash
python main.py
```

---

## 🧭 First-time walkthrough

1. **Log in as admin** with the username and password from step 5.
2. **Class Manager** → add the signs you want (a few examples are already there).
3. **Collect Images** → *Start Camera*, pick a class, press **Space** and hold the sign. Aim for **100+ images per class** with small changes in angle, distance and lighting. (Or use **Upload Images** if you already have pictures.)
4. **Create Dataset** → *Process Images*. This creates `data.pickle`.
5. **Train Model** → *Train Model*. You will see the accuracy, and `model.p` is saved.
6. **Live Detection** → *Start Detection* and try your signs.
7. To let others practise, they click **Register New Account** on the login screen and log in as normal users.

> If you add, delete or re-order classes later, run **Create Dataset** and **Train Model** again so the labels stay correct.

---

## 🩺 Troubleshooting

| Problem | What to do |
|---|---|
| `module 'mediapipe' has no attribute 'solutions'` | You have a too-new MediaPipe. Run `pip install "mediapipe==0.10.21" "numpy<2"` |
| `No module named 'tkinter'` (Linux) | `sudo apt install python3-tk` |
| "Cannot open camera 0" | Close other apps using the webcam, then try camera index 1, 2 or 3 in the left sidebar |
| "Model mismatch" in Live Detection | Run **Create Dataset** and **Train Model** again |
| Training error about "least populated class" | Every class needs at least 2 pictures where a hand is detected |
| Strange `cv2` errors after installing OpenCV packages | Uninstall extra OpenCV packages (`pip uninstall opencv-python opencv-python-headless`), then `pip install --force-reinstall -r requirements.txt` |
| Predictions are wrong when "Flip camera" is on | Collect your training images with the same camera view you use for detection (see KNOWN_ISSUES.md) |

More details are in **[KNOWN_ISSUES.md](KNOWN_ISSUES.md)**.

---

## 🛠 Built with
Python · Tkinter · MediaPipe · OpenCV · scikit-learn · NumPy · Pillow

## 🤝 Contributing
Ideas, bug reports and pull requests are welcome. Please check **KNOWN_ISSUES.md** first – there are plenty of good starter tasks in there.

## 📄 Licence
Add the licence you prefer (for example MIT) as a `LICENSE` file.

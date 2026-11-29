# Known Issues & Limitations

Hi! This page is an honest list of the rough edges I know about in **Sign Language Detector Studio**.
None of them stop the app from working for a normal demo, but I would rather you hear about them from me
than discover them the hard way. If you want to help, every item below is a good starter task.

Legend: 🔴 important · 🟠 can cause wrong results or crashes · 🟡 polish / cleanup

---

## 🔴 Security

**1. Passwords are hashed with plain SHA-256 (no salt)** — `slds/managers/auth.py`
Two users with the same password get the same hash, and SHA-256 is fast to brute-force.
*Fix idea:* use `bcrypt`, `argon2` or `hashlib.scrypt` with a random salt per user.

**2. The built-in admin account is rewritten on every launch** — `slds/managers/auth.py`
At start-up the admin entry is replaced, so its password always resets to whatever is configured and its
login count / last-login history is lost. In the earliest version of this project the admin username and password were
also written directly in the source code. They are now read from the `SLDS_ADMIN_USER` and `SLDS_ADMIN_PASS`
environment variables, but the fallback default (`admin` / `ChangeMe123!`) is public, so **always set your own**.

**3. The OTP for admin sign-up is only simulated** — `slds/windows/register_window.py`
The code is shown in a pop-up instead of being sent by email or SMS. Also, the *Register New Account* button
always creates a normal **user**, so the admin sign-up screen can't be reached from the UI right now.

**4. `model.p` and `data.pickle` are loaded with `pickle`**
Loading a pickle file can run code. Only load model/data files that you created yourself.

---

## 🟠 Wrong results or crashes

**5. New MediaPipe versions break hand detection**
The app uses the classic `mp.solutions.hands` API. MediaPipe 0.10.30 and newer no longer include it, which gives
`module 'mediapipe' has no attribute 'solutions'`. `requirements.txt` pins `mediapipe==0.10.21`, which works.
*Fix idea:* port to the newer MediaPipe Tasks `HandLandmarker` API.

**6. "Flip camera" can make predictions worse** — `slds/pages/detect_page.py`
Flip is only applied during live detection. Training images are never flipped, and the left/right hand order of the features
depends on MediaPipe's Left/Right labels, which swap when the image is mirrored. Turning flip on can therefore
confuse a model that was trained without it.
*Fix idea:* apply the same flip setting when collecting images and when creating the dataset.

**7. Labels are tied to the class position** — `slds/pages/dataset_page.py`, `slds/pages/train_page.py`
The dataset stores each class by its position in the list. If you re-order, add or delete classes after
*Create Dataset* and before *Train Model*, names can end up on the wrong signs.
*Workaround:* re-run **Create Dataset** and **Train Model** after any change to the class list.

**8. Training fails if a class has fewer than 2 usable samples** — `slds/pages/train_page.py`
The split uses `stratify`, and scikit-learn raises an error when a class has only one sample. Images where no hand is
found are skipped silently (only counted in the console), so a class can end up with too few samples.

**9. The model always answers, even for unknown signs** — `slds/pages/detect_page.py`
It uses `predict()` and never looks at probabilities, so any hand shape gets *some* label.
The "Confidence" setting only controls how sure MediaPipe must be that it sees a hand, not how sure the classifier is.
*Fix idea:* use `predict_proba()` and show "Unknown" under a threshold.

**10. New pictures can overwrite old ones** — collect, upload and folder-copy
New files are named using the *count* of existing files (`0.jpg`, `1.jpg`, …). If you delete some images by hand,
the next number can collide with a file that still exists. The upload page also counts only `.jpg/.jpeg/.png`
when picking the next number, while the other pages count more types.
*Fix idea:* use unique names (timestamp or UUID).

**11. Features depend on hand size and camera distance** — `slds/vision.py`
Landmarks are shifted so the top-left of the hand is the origin, but they are not scaled, and the depth (z) value is ignored.
Signs shown much closer or farther than in training may be misread. Only single-frame (static) signs are supported.

**12. Tkinter is touched from background threads** — collect, upload, dataset, train and detect pages
Worker threads update labels, progress bars, and even open message boxes directly. Tkinter is not thread-safe, so on some
machines you may see a rare freeze or a "main thread is not in main loop" error.
*Fix idea:* use the existing `log_queue` / `after()` pattern so only the main thread changes the UI.

**13. "Stop" on the Collect page also stops the camera**
Pressing Stop ends the whole camera session, so you need to press *Start Camera* again.

---

## 🟡 Not finished / cleanup

**14. Word-builder settings do nothing yet** — The Settings page saves "word builder" and "hold frames",
but Live Detection only shows the latest sign (it clears after 5 seconds).

**15. Google sign-in is not connected** — `slds/google_oauth.py` has working-looking helper functions, but nothing in the UI calls them.

**16. Windows-first design**
Camera opening tries `CAP_DSHOW` (Windows) first, fonts are Segoe UI / Consolas, and mouse-wheel scrolling uses the Windows
delta value, so scrolling with the wheel may not work well on macOS or Linux. The ▲▼ / scrollbar still work.

**17. Files are stored relative to where you start the app**
`./data`, `./model.p`, `./users.json`, … are created in the current folder. Always run `python main.py` from the project folder.
Accounts and settings are created as soon as the app starts (even before you log in).

**18. Duplicated code** — `slds/apps/admin_app.py` and `slds/apps/user_app.py` share a lot of copy-pasted code
(fonts, camera open/close, status bar). The login and logout flow also starts nested `mainloop()` calls, which works but is fragile.

**19. Leftovers**
Window titles still say "v3". Unused code: `hog_features` and the `HOG_*` constants, `ensure_model`, `load_mp`, `run_detector`,
`get_feat_size`, the `urllib.request` import in `google_oauth.py`, and the unused variables `cnt` (learning page) and `rb_bg` (user management page).
Several `json.load(open(...))` / `pickle.load(open(...))` calls never close the file.

**20. No automated tests and no licence file yet.**

---

Found something that is not on this list? Please open an issue and tell me what you did, what you expected and what happened. Thank you! 💙

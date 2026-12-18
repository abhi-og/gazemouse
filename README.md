# GazeMouse

Minimalist macOS eye-tracking cursor control using your MacBook's webcam, **MediaPipe FaceLandmarker**, **PyAutoGUI**, and **PyQt6**.

[![Download GazeMouse](https://img.shields.io/badge/Download-GazeMouse%20ZIP-0A84FF?style=for-the-badge&logo=github)](https://github.com/abhi-og/gazemouse/archive/refs/heads/main.zip)
[![Platform](https://img.shields.io/badge/Platform-macOS-lightgrey?style=for-the-badge&logo=apple)](#macos-permissions)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

---

## Features
- **Eye-Tracking Cursor Movement:** Smooth iris-based gaze control with sensitivity, responsiveness (EMA smoothing), deadzone, and one-click **Recenter**.
- **Two Selectable Click Modes:**
  - **Mode A — Left & Right Winks:** Left wink = Left Click, Right wink = Right Click, normal simultaneous blink = Ignored (plus optional **Swap Left/Right** toggle).
  - **Mode B — Blink Timing:** Quick double-blink = Left Click, deliberate long blink (~0.5–0.8s) = Right Click, single blink = Ignored.
- **Interactive First-Launch User Guide:** 4-step onboarding with live macOS Camera & Accessibility permission checks and a live **"Try it"** click & eye-state tester.
- **Minimalist Dashboard:** Status pill (`Active`, `Paused`, `No Face Detected`), Start/Pause button, active mode badge, Settings, Guide (`?`), and an optional hidden-by-default Mini Webcam Preview.
- **Windows-Ready Architecture:** OS-specific permissions and hotkeys are isolated behind `src/platform/`.

---

## How to Download & Install

> **Requirements:** macOS with a webcam and **Python 3.10 – 3.12** installed.

### Option 1: Direct Download (No Git Needed)
1. Click the **[Download GazeMouse ZIP](https://github.com/abhi-og/gazemouse/archive/refs/heads/main.zip)** button above.
2. Double-click `gazemouse-main.zip` to unzip it, then open **Terminal** inside that folder:
   ```bash
   cd ~/Downloads/gazemouse-main
   ```

### Option 2: Clone with Git
```bash
git clone https://github.com/abhi-og/gazemouse.git
cd gazemouse
```

### Set Up Virtual Environment & Run
```bash
# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch GazeMouse
python main.py
```

---

## macOS Permissions
On first launch, macOS requires two permissions (the built-in User Guide checks both live and links straight to System Settings):
1. **Camera** (`System Settings > Privacy & Security > Camera`) — for webcam eye tracking.
2. **Accessibility** (`System Settings > Privacy & Security > Accessibility`) — for moving the OS mouse cursor and clicking via PyAutoGUI.

> **Tip:** If your iPhone Continuity Camera hijacks index `0`, open **Settings** (`⚙`) and change **Camera Index** to `1`.

---

## How to Use

1. **Complete the Onboarding Guide:** On first launch, follow the 4-step guide to verify permissions and test your winks/blinks safely in the **"Try it"** area (you can reopen it anytime via the **`?`** button).
2. **Start Tracking:** Click **Start Tracking** on the dashboard (the status pill turns green: `● Active`).
3. **Move the Cursor:** Sit centered at arm's length with even lighting and look naturally where you want the cursor to go. Click **Recenter** if you shift posture.
4. **Click Using Your Chosen Mode:**
   - **Mode A — Wink Mode** *(default)*:
     - **Left Wink** → Left Click
     - **Right Wink** → Right Click
     - **Normal Blink (both eyes)** → Ignored
     - *(If mirroring feels inverted, enable **Swap Left / Right** in Settings `⚙`.)*
   - **Mode B — Blink Timing**:
     - **Quick Double-Blink** → Left Click
     - **Deliberate Long Blink (~0.5–0.8s)** → Right Click
     - **Single Blink** → Ignored
5. **Pause / Resume Anytime:** Press the global hotkey **`Cmd+Shift+Space`** (configurable in Settings, e.g., `Esc`) whenever you want to look away or use your trackpad normally.
   - **Safety Failsafe:** Moving the cursor into any extreme corner of the screen automatically pauses PyAutoGUI.

---

## Running Tests

```bash
./venv/bin/python -m pytest -v
```

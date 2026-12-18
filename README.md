# GazeMouse

Minimalist macOS eye-tracking cursor control using your MacBook's webcam, **MediaPipe FaceLandmarker**, **PyAutoGUI**, and **PyQt6**.

## Features
- **Eye-Tracking Cursor Movement:** Smooth iris-based gaze control with sensitivity, responsiveness (EMA smoothing), deadzone, and one-click **Recenter**.
- **Two Selectable Click Modes:**
  - **Mode A — Left & Right Winks:** Left wink = Left Click, Right wink = Right Click, normal simultaneous blink = Ignored (plus optional **Swap Left/Right** toggle).
  - **Mode B — Blink Timing:** Quick double-blink = Left Click, deliberate long blink (~0.5–0.8s) = Right Click, single blink = Ignored.
- **Interactive First-Launch User Guide:** 4-step onboarding with live macOS Camera & Accessibility permission checks and a live **"Try it"** click & eye-state tester.
- **Minimalist Dashboard:** Status pill (`Active`, `Paused`, `No Face Detected`), Start/Pause button, active mode badge, Settings, Guide (`?`), and an optional hidden-by-default Mini Webcam Preview.
- **Windows-Ready Architecture:** OS-specific permissions and hotkeys are isolated behind `src/platform/`.

## Setup & Run

```bash
# 1. Activate virtual environment
source venv/bin/activate

# 2. Run GazeMouse
python main.py
```

## macOS Permissions
On first launch, macOS will require:
1. **Camera** (`System Settings > Privacy & Security > Camera`) — for webcam eye tracking.
2. **Accessibility** (`System Settings > Privacy & Security > Accessibility`) — for moving the OS mouse cursor and clicking via PyAutoGUI.

> **Tip:** If your iPhone Continuity Camera hijacks index `0`, open **Settings** (`⚙`) and change **Camera Index** to `1`.

## Running Tests

```bash
./venv/bin/pytest
```

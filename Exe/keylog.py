import time
import math
from collections import deque
from queue import Queue
from pynput import keyboard, mouse
from pynput.keyboard import Key
from win10toast import ToastNotifier
import os

# CONFIG
WINDOW_SECONDS = 2

FAST_TYPING_THRESHOLD = 6        # keys per second
BACKSPACE_STREAK_THRESHOLD = 5
KEY_GAP_THRESHOLD = 0.15         # seconds between keys (continuous typing)

MOUSE_SPEED_THRESHOLD = 1500     # pixels per second
MOUSE_JITTER_THRESHOLD = 6       # direction changes

PRINT_COOLDOWN = 2               # seconds


# Keyboard tracking
key_times = deque()
backspace_streak = 0
last_key_time = None

# Mouse tracking
mouse_positions = deque()

# Cooldown
last_print_time = 0

# Event queue
result_queue = Queue()

# Stop flag
stop_program = False


def send_win_alerts(event):

    if (str(event["detail"])=="frantic correction"):
        toast = ToastNotifier()
        toast.show_toast(
            "Gentle Alert from your Backspace Bestie🫂",
            "It's okay to slow down. Nothing needs to be perfect right now",
            duration=5,
            threaded=False
        )
    elif(str(event["detail"])=="focused fast typing"):
        toast = ToastNotifier()
        toast.show_toast(
            "Soft Focus Reminder💡",
            "No need to push yourself too hard. Take a deep breath and keep going",
            duration=5,
            threaded=False
        )

    elif(str(event["detail"])=="jittery fast mouse movement"):
        toast = ToastNotifier()
        toast.show_toast(
            "Tiny Frustration Detected⚠️",
            "Take a short break. A few deep breaths can help clear your mind",
            duration=5,
            threaded=False
        )

def can_print():
    """Throttle events to avoid spamming the queue."""
    global last_print_time
    now = time.time()
    if now - last_print_time > PRINT_COOLDOWN:
        last_print_time = now
        return True
    return False

# ---------- Keyboard Logic ----------
def on_press(key):
    global backspace_streak, last_key_time, stop_program

    # Stop program on ESC key
    if key == Key.esc:
        stop_program = True
        return False  # stops the listener

    now = time.time()
    key_times.append(now)

    # Remove old timestamps
    while key_times and now - key_times[0] > WINDOW_SECONDS:
        key_times.popleft()

    keys_per_sec = len(key_times) / WINDOW_SECONDS

    # Gap between keystrokes
    gap = 0
    if last_key_time:
        gap = now - last_key_time
    last_key_time = now

    # Backspace tracking
    if key == keyboard.Key.backspace:
        backspace_streak += 1
    else:
        backspace_streak = 0

    # --- Detection ---
    if (
        keys_per_sec > FAST_TYPING_THRESHOLD
        and gap < KEY_GAP_THRESHOLD
        and backspace_streak == 0
    ):
        if can_print():
            result_queue.put({
                "source": "keyboard",
                "type": "CALM",
                "detail": "focused fast typing",
                "timestamp": now
            })

    elif (
        keys_per_sec > FAST_TYPING_THRESHOLD
        and backspace_streak >= BACKSPACE_STREAK_THRESHOLD
    ):
        if can_print():
            result_queue.put({
                "source": "keyboard",
                "type": "SLOW_DOWN",
                "detail": "frantic correction",
                "timestamp": now
            })


# ---------- Mouse Logic ----------
def on_move(x, y):
    now = time.time()
    mouse_positions.append((x, y, now))

    while mouse_positions and now - mouse_positions[0][2] > WINDOW_SECONDS:
        mouse_positions.popleft()

    if len(mouse_positions) < 3:
        return

    distance = 0
    direction_changes = 0

    for i in range(1, len(mouse_positions)):
        x1, y1, _ = mouse_positions[i - 1]
        x2, y2, _ = mouse_positions[i]
        dx = x2 - x1
        dy = y2 - y1
        distance += math.hypot(dx, dy)

        if i >= 2:
            px, py, _ = mouse_positions[i - 2]
            prev_dx = x1 - px
            prev_dy = y1 - py

            if (dx * prev_dx < 0) or (dy * prev_dy < 0):
                direction_changes += 1

    speed = distance / WINDOW_SECONDS

    if (
        speed > MOUSE_SPEED_THRESHOLD
        and direction_changes > MOUSE_JITTER_THRESHOLD
    ):
        if can_print():
            result_queue.put({
                "source": "mouse",
                "type": "FRUSTRATED",
                "detail": "jittery fast mouse movement",
                "timestamp": now
            })


# ---------- Start Function ----------
def start_listn():
    """
    Starts keyboard and mouse listeners.
    Returns a thread-safe queue to read events in real time.
    """
    keyboard_listener = keyboard.Listener(on_press=on_press)
    mouse_listener = mouse.Listener(on_move=on_move)

    keyboard_listener.start()
    mouse_listener.start()

    print("Monitoring input behavior (Press ESC to stop)")

    return result_queue


# ---------- Example Usage ----------
def listn():
    q = start_listn()

    try:
        while not stop_program:
            try:
                event = q.get(timeout=0.5)  # wait for an event
                print("EVENT:", event)
                send_win_alerts(event)
            except:
                pass  # no event yet
    except KeyboardInterrupt:
        pass

    print("\n🔴 Stopped monitoring.")

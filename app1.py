"""
TA Grading Queue Organizer  (CISC 121 project)

Keeps a queue of student submissions ordered by submission time (earliest first)
using a hand-written MERGE SORT, and animates every split / compare / merge step.

Data type: each submission is a dict
    {"student_id": "20481234", "submitted_at": "2026-12-06 14:30:00", "file_name": "a3.py"}
The queue is a Python list of these dicts.
No sorted(), list.sort(), min(), max() etc. is used for the sorting itself.
"""
import os
import random
import re
from datetime import datetime, timedelta
from html import escape

import gradio as gr

# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------
TIME_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M")
SAVE_FORMAT = "%Y-%m-%d %H:%M:%S"
ALLOWED_EXT = (".py", ".ipynb", ".pdf", ".zip", ".txt", ".docx")
MAX_QUEUE = 40
SAMPLE_FILES = ["a3_solution.py", "lab4.ipynb", "assignment3.zip", "report.pdf", "project_final.py"]


# ----------------------------------------------------------------------------
# Data helpers (creating + validating records)
# ----------------------------------------------------------------------------
def parse_time(text):
    """Turn 'YYYY-MM-DD HH:MM[:SS]' into a datetime. Raises ValueError if invalid."""
    text = str(text).strip()
    for fmt in TIME_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError("Time must look like 2026-12-06 14:30 (YYYY-MM-DD HH:MM).")


def make_record(student_id, submitted_at, file_name):
    """Validate the three fields and return a clean record. Raises ValueError with a helpful message."""
    student_id = str(student_id).strip()
    file_name = str(file_name).strip()
    if not re.fullmatch(r"\d{8}", student_id):
        raise ValueError("Student ID must be exactly 8 digits (e.g. 20481234).")
    if not file_name or "/" in file_name or "\\" in file_name:
        raise ValueError("File name is required and cannot contain slashes.")
    if not file_name.lower().endswith(ALLOWED_EXT):
        raise ValueError("File name must end with one of: " + ", ".join(ALLOWED_EXT))
    when = parse_time(submitted_at)
    return {
        "student_id": student_id,
        "submitted_at": when.strftime(SAVE_FORMAT),
        "file_name": file_name,
    }


def random_record(rng):
    """Generate one realistic submission, sometime in the last 72 hours."""
    when = datetime.now().replace(microsecond=0) - timedelta(minutes=rng.randint(0, 72 * 60))
    return make_record(str(rng.randint(10000000, 99999999)), when.strftime(SAVE_FORMAT), rng.choice(SAMPLE_FILES))


def submitted_first(a, b):
    """True if record a was submitted at the same time or earlier than record b (<= keeps the sort stable)."""
    return parse_time(a["submitted_at"]) <= parse_time(b["submitted_at"])


def is_sorted(queue):
    """Check the queue is in non-decreasing time order (used for status messages only)."""
    for i in range(len(queue) - 1):
        if not submitted_first(queue[i], queue[i + 1]):
            return False
    return True


# ----------------------------------------------------------------------------
# MERGE SORT with a recorded "trace" for the animation
# ----------------------------------------------------------------------------
def merge_sort_trace(records):
    """
    Sort `records` by submission time (earliest first) with top-down Merge Sort.

    Returns (sorted_list, frames, comparisons).
    Each frame = {"items": [...], "roles": [...], "msg": "..."} is a snapshot for the GUI.
    roles (one per item): idle | left | right | cmp | merged | done
    The input list is NOT modified.
    """
    arr = list(records)          # work on a copy
    n = len(arr)
    frames = []
    comparisons = 0

    def snap(items, roles, msg):
        frames.append({"items": list(items), "roles": list(roles), "msg": msg})

    def short(r):
        return f"{r['student_id']} ({r['submitted_at'][5:16]})"

    def sort(lo, hi):
        """DIVIDE: recursively split arr[lo..hi] into halves until size 1."""
        if lo >= hi:                      # base case: 0 or 1 item is already sorted
            return
        mid = (lo + hi) // 2
        roles = ["idle"] * n
        for i in range(lo, mid + 1):
            roles[i] = "left"
        for i in range(mid + 1, hi + 1):
            roles[i] = "right"
        snap(arr, roles, f"SPLIT positions {lo + 1}–{hi + 1} into a left half "
                         f"({lo + 1}–{mid + 1}) and a right half ({mid + 2}–{hi + 1}).")
        sort(lo, mid)
        sort(mid + 1, hi)
        merge(lo, mid, hi)

    def merge(lo, mid, hi):
        """CONQUER: merge two sorted halves arr[lo..mid] and arr[mid+1..hi]."""
        nonlocal comparisons
        left = arr[lo:mid + 1]           # copy of left half
        right = arr[mid + 1:hi + 1]      # copy of right half
        i = j = 0
        merged = []                      # output built so far
        while i < len(left) and j < len(right):
            comparisons += 1
            take_left = submitted_first(left[i], right[j])   # <= : ties go left (stable)
            # Picture of the whole queue: [before] + merged + rest of left + rest of right + [after]
            items = arr[:lo] + merged + left[i:] + right[j:] + arr[hi + 1:]
            roles = (["idle"] * lo + ["merged"] * len(merged) + ["left"] * (len(left) - i)
                     + ["right"] * (len(right) - j) + ["idle"] * (n - hi - 1))
            a_pos = lo + len(merged)               # position of left[i] in the picture
            b_pos = a_pos + (len(left) - i)        # position of right[j]
            roles[a_pos] = "cmp"
            roles[b_pos] = "cmp"
            winner = left[i] if take_left else right[j]
            why = " (tie → left goes first, keeping arrival order)" if (
                take_left and left[i]["submitted_at"] == right[j]["submitted_at"]) else ""
            snap(items, roles, f"COMPARE {short(left[i])} (left) vs {short(right[j])} (right): "
                               f"{winner['student_id']} was submitted first{why}, so it moves to the merged output.")
            if take_left:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                j += 1
        # One half is empty: everything left in the other half is already in order.
        while i < len(left):
            merged.append(left[i])
            i += 1
        while j < len(right):
            merged.append(right[j])
            j += 1
        for k in range(len(merged)):     # write merged run back into arr
            arr[lo + k] = merged[k]
        roles = ["idle"] * n
        for k in range(lo, hi + 1):
            roles[k] = "merged"
        snap(arr, roles, f"MERGED positions {lo + 1}–{hi + 1} into one sorted run.")

    if n >= 2:
        snap(arr, ["idle"] * n, "START: the queue in arrival order (not sorted yet).")
        sort(0, n - 1)
        snap(arr, ["done"] * n, "DONE: the queue is sorted — earliest submission is first in line.")
    return arr, frames, comparisons


# ----------------------------------------------------------------------------
# Rendering the queue / frames as HTML
# ----------------------------------------------------------------------------
ROLE_STYLE = {          # role: (background, border colour, tag label)
    "idle":   ("transparent", "rgba(128,128,128,.35)", ""),
    "left":   ("rgba(59,130,246,.18)", "#3b82f6", "◀ left half"),
    "right":  ("rgba(249,115,22,.18)", "#f97316", "right half ▶"),
    "cmp":    ("rgba(234,179,8,.45)", "#eab308", "⚖ comparing"),
    "merged": ("rgba(34,197,94,.22)", "#22c55e", "✔ merged"),
    "done":   ("rgba(34,197,94,.22)", "#22c55e", "✔ sorted"),
}

LEGEND = (
    "<div style='display:flex;flex-wrap:wrap;gap:8px;font-size:.85em;margin:6px 0'>"
    "<span style='border:2px solid #3b82f6;background:rgba(59,130,246,.18);padding:2px 8px;border-radius:6px'>Left half</span>"
    "<span style='border:2px solid #f97316;background:rgba(249,115,22,.18);padding:2px 8px;border-radius:6px'>Right half</span>"
    "<span style='border:2px solid #eab308;background:rgba(234,179,8,.45);padding:2px 8px;border-radius:6px'>Two items being compared</span>"
    "<span style='border:2px solid #22c55e;background:rgba(34,197,94,.22);padding:2px 8px;border-radius:6px'>Merged / sorted</span>"
    "<span style='border:2px solid rgba(128,128,128,.35);padding:2px 8px;border-radius:6px;opacity:.6'>Not involved right now</span>"
    "</div>"
    "<div style='font-size:.8em;opacity:.8'>The purple bar is the submission time: a SHORT bar = submitted EARLY. "
    "A sorted queue looks like a staircase going up.</div>"
)


def render_view(items, roles, header, msg):
    """Build the HTML for one picture of the queue."""
    if not items:
        return ("<div style='padding:16px;opacity:.7'>The queue is empty. "
                "Add a submission or load sample data to begin.</div>")
    stamps = [parse_time(r["submitted_at"]) for r in items]
    t_min, t_max = stamps[0], stamps[0]
    for t in stamps:                       # find earliest/latest without min()/max()
        if t < t_min:
            t_min = t
        if t > t_max:
            t_max = t
    span = (t_max - t_min).total_seconds()
    busy = any(r != "idle" for r in roles)

    rows = []
    for pos, (rec, role, t) in enumerate(zip(items, roles, stamps), start=1):
        bg, border, tag = ROLE_STYLE[role]
        pct = 100 if span == 0 else 6 + 94 * (t - t_min).total_seconds() / span
        opacity = 0.5 if (busy and role == "idle") else 1
        rows.append(
            f"<div style='display:flex;align-items:center;gap:10px;padding:5px 10px;margin:3px 0;"
            f"border-radius:8px;border:2px solid {border};background:{bg};opacity:{opacity};min-width:560px'>"
            f"<div style='width:26px;text-align:right;font-weight:700'>{pos}</div>"
            f"<div style='width:84px;font-family:monospace'>{escape(rec['student_id'])}</div>"
            f"<div style='width:140px;font-size:.9em'>{escape(rec['submitted_at'])}</div>"
            f"<div style='width:140px;font-size:.9em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap'>{escape(rec['file_name'])}</div>"
            f"<div style='flex:1;background:rgba(128,128,128,.2);border-radius:4px;height:10px'>"
            f"<div style='width:{pct:.1f}%;height:100%;border-radius:4px;background:#6366f1'></div></div>"
            f"<div style='width:96px;font-size:.78em'>{tag}</div></div>"
        )
    return (f"<div style='font-weight:600;margin-bottom:2px'>{escape(header)}</div>"
            f"<div style='margin:4px 0 8px 0'>{escape(msg)}</div>"
            f"<div style='overflow-x:auto'>{''.join(rows)}</div>")


def render_frame(frames, step):
    step = max(0, min(int(step), len(frames) - 1))
    f = frames[step]
    return render_view(f["items"], f["roles"], f"Step {step + 1} of {len(frames)}", f["msg"])


def render_static(queue):
    note = ("Queue is sorted ✔" if is_sorted(queue) else "Queue is NOT sorted yet — press “Sort queue”.")
    if len(queue) < 2:
        note = "Add at least 2 submissions to see Merge Sort in action."
    return render_view(queue, ["idle"] * len(queue), f"Current queue ({len(queue)} submissions)", note)


# ----------------------------------------------------------------------------
# Gradio event handlers.  Shared outputs: queue, frames, view, status, slider, timer
# ----------------------------------------------------------------------------
def outputs(queue, frames, status, play=False):
    view = render_frame(frames, 0) if frames else render_static(queue)
    slider = gr.Slider(minimum=0, maximum=max(len(frames) - 1, 1), value=0, step=1, interactive=bool(frames))
    return queue, frames, view, status, slider, gr.Timer(active=play and bool(frames))


def sort_queue(queue, prefix=""):
    """Run Merge Sort on the queue and build the status message."""
    if len(queue) < 2:
        return outputs(queue, [], prefix + ("Nothing to sort yet — the queue needs at least 2 submissions."))
    sorted_q, frames, comps = merge_sort_trace(queue)
    first = sorted_q[0]
    status = (f"{prefix}✅ Sorted {len(sorted_q)} submissions with Merge Sort using {comps} comparisons "
              f"({len(frames)} animation steps). **Next to grade:** student {first['student_id']} "
              f"— `{first['file_name']}` submitted {first['submitted_at']}.")
    return outputs(sorted_q, frames, status, play=True)


def add_random(count, auto, queue):
    queue = list(queue)
    room = MAX_QUEUE - len(queue)
    if room <= 0:
        return outputs(queue, [], f"⚠️ The queue is full ({MAX_QUEUE} max). Clear it or grade some work first.")
    count = int(count or 1)
    added = min(count, room)
    rng = random.Random()
    for _ in range(added):
        queue.append(random_record(rng))
    note = f"Added {added} new submission(s). " + ("" if added == count else f"(Limited by max queue size {MAX_QUEUE}.) ")
    if auto:
        return sort_queue(queue, note)
    return outputs(queue, [], note + "Auto-sort is off, so they were placed at the end — press “Sort queue”.")


def add_manual(student_id, when, file_name, auto, queue):
    queue = list(queue)
    if len(queue) >= MAX_QUEUE:
        return outputs(queue, [], f"⚠️ The queue is full ({MAX_QUEUE} max).")
    if not str(when or "").strip():                      # blank time = right now
        when = datetime.now().strftime(SAVE_FORMAT)
    try:
        rec = make_record(student_id, when, file_name)
    except ValueError as err:
        return outputs(queue, [], f"❌ {err}")
    if rec in queue:
        return outputs(queue, [], "❌ That exact submission is already in the queue.")
    queue.append(rec)
    note = f"Added {rec['student_id']}'s `{rec['file_name']}`. "
    if auto:
        return sort_queue(queue, note)
    return outputs(queue, [], note + "Auto-sort is off — press “Sort queue”.")


def load_sample(_queue):
    rng = random.Random(121)                              # fixed seed: same sample every time
    queue = []
    while len(queue) < 8:
        rec = random_record(rng)
        if rec not in queue:
            queue.append(rec)
    return outputs(queue, [], "Loaded 8 sample submissions in random (arrival) order. Press “Sort queue”.")


def clear_queue(_queue):
    return outputs([], [], "Queue cleared.")


def sort_clicked(queue):
    return sort_queue(list(queue))


# --- animation controls ---
def go_step(frames, step, delta):
    if not frames:
        return 0, render_static([]), gr.Timer(active=False)
    new = max(0, min(int(step) + delta, len(frames) - 1))
    return new, render_frame(frames, new), gr.Timer(active=False)


def prev_step(frames, step):
    return go_step(frames, step, -1)


def next_step(frames, step):
    return go_step(frames, step, +1)


def play(frames, step):
    if not frames:
        return 0, render_static([]), gr.Timer(active=False)
    start = 0 if int(step) >= len(frames) - 1 else int(step)
    return start, render_frame(frames, start), gr.Timer(active=True)


def pause(frames, step):
    return gr.Timer(active=False)


def tick(frames, step):
    """Called by the timer: advance one frame, stop at the end."""
    if not frames:
        return 0, gr.update(), gr.Timer(active=False)
    nxt = min(int(step) + 1, len(frames) - 1)
    return nxt, render_frame(frames, nxt), gr.Timer(active=nxt < len(frames) - 1)


def jump(frames, step):
    if not frames:
        return gr.update()
    return render_frame(frames, step)


# ----------------------------------------------------------------------------
# User interface
# ----------------------------------------------------------------------------
with gr.Blocks(title="TA Grading Queue Organizer") as demo:
    queue_state = gr.State([])
    frames_state = gr.State([])

    gr.Markdown(
        "# 📥 TA Grading Queue Organizer\n"
        "Submissions must be graded **earliest first**. This app keeps the queue in order using **Merge Sort** "
        "and shows every step.\n\n"
        "**How to use:** 1) Add submissions (random, by hand, or load samples) → 2) press **Sort queue** "
        "(or leave *Auto-sort* on) → 3) watch the animation; use ◀ ▶ or the slider to go step by step."
    )

    with gr.Row():
        with gr.Column(scale=1, min_width=300):
            auto = gr.Checkbox(value=True, label="Auto-sort & animate whenever I add a submission")
            gr.Markdown("### Add submissions")
            count = gr.Slider(1, 10, value=1, step=1, label="How many random submissions?")
            add_btn = gr.Button("➕ Add submission(s)", variant="primary")
            with gr.Accordion("Add one by hand", open=False):
                sid = gr.Textbox(label="Student ID (8 digits)", placeholder="20481234")
                when = gr.Textbox(label="Submitted at (blank = now)", placeholder="2026-12-06 14:30")
                fname = gr.Textbox(label="File name", placeholder="assignment3.py")
                manual_btn = gr.Button("Add this submission")
            with gr.Row():
                sample_btn = gr.Button("Load 8 samples")
                clear_btn = gr.Button("Clear queue")
        with gr.Column(scale=3):
            status = gr.Markdown("Queue is empty. Add some submissions to get started.")
            sort_btn = gr.Button("🔀 Sort queue (Merge Sort)", variant="primary")
            with gr.Row():
                prev_btn = gr.Button("◀ Prev")
                play_btn = gr.Button("▶ Play")
                pause_btn = gr.Button("⏸ Pause")
                next_btn = gr.Button("Next ▶")
            step_slider = gr.Slider(0, 1, value=0, step=1, label="Animation step", interactive=False)
            speed = gr.Slider(0.2, 2.0, value=0.8, step=0.1, label="Seconds per step")
            gr.HTML(LEGEND)
            view = gr.HTML(render_static([]))
            timer = gr.Timer(0.8, active=False)

    outs = [queue_state, frames_state, view, status, step_slider, timer]

    add_btn.click(add_random, [count, auto, queue_state], outs)
    manual_btn.click(add_manual, [sid, when, fname, auto, queue_state], outs)
    sample_btn.click(load_sample, [queue_state], outs)
    clear_btn.click(clear_queue, [queue_state], outs)
    sort_btn.click(sort_clicked, [queue_state], outs)

    prev_btn.click(prev_step, [frames_state, step_slider], [step_slider, view, timer])
    next_btn.click(next_step, [frames_state, step_slider], [step_slider, view, timer])
    play_btn.click(play, [frames_state, step_slider], [step_slider, view, timer])
    pause_btn.click(pause, [frames_state, step_slider], [timer])
    step_slider.input(jump, [frames_state, step_slider], [view])
    timer.tick(tick, [frames_state, step_slider], [step_slider, view, timer])
    speed.change(lambda s: gr.Timer(value=s), [speed], [timer])

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 7860)))

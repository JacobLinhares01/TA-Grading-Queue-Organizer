
"""
Jacob Linhares
TA Grading Queue Organizer
CISC 121
08/12/2026

V_ = 1.00
.__ = 1
"""

import random
from datetime import datetime, timedelta

import gradio as gr


# ----------------------------------------------------------------------------
# 1. CONSTANTS AND CONFIGURATION
# ----------------------------------------------------------------------------

TIME_FMT = "%Y-%m-%d %H:%M:%S"       # Standard timestamp format.
MAX_QUEUE = 30                        # Maximum number of submissions.
DEADLINE = datetime(2026, 12, 10, 23, 59, 0)


# ----------------------------------------------------------------------------
# 2. MERGE SORT ALGORITHM
# ----------------------------------------------------------------------------

def merge_sort_with_steps(records):
    """Sort submissions using Merge Sort while recording animation frames."""

    arr = list(records)               # Work on a copy of the original queue.
    n = len(arr)

    frames = []                       # Stores animation frames.
    comparisons = 0                   # Tracks the total number of comparisons.

    # ------------------------------------------------------------------------
    # ANIMATION FRAME GENERATOR
    # ------------------------------------------------------------------------

    def snap(view, roles, msg):
        # Save the current sorting state for the animation.
        frames.append({
            "items": list(view),
            "roles": list(roles),
            "msg": msg
        })

    # ------------------------------------------------------------------------
    # RECURSIVE MERGE SORT
    # ------------------------------------------------------------------------

    def merge_sort(lo, hi):
        # Base case: A list with 0 or 1 elements is already sorted.
        if hi - lo <= 1:
            return

        mid = (lo + hi) // 2           # Find the midpoint.

        # Colour the two halves to show how the list is divided.
        roles = ["idle"] * n

        for k in range(lo, mid):
            roles[k] = "left"

        for k in range(mid, hi):
            roles[k] = "right"

        # Display the current division.
        snap(arr, roles,
             f"**Split** positions {lo + 1}–{hi} into a left half "
             f"({mid - lo} item(s)) and a right half ({hi - mid} item(s)).")

        merge_sort(lo, mid)            # Sort the left half.
        merge_sort(mid, hi)            # Sort the right half.
        merge(lo, mid, hi)             # Combine both sorted halves.

    # ------------------------------------------------------------------------
    # MERGE TWO SORTED HALVES
    # ------------------------------------------------------------------------

    def merge(lo, mid, hi):
        """Combine two sorted sections into one sorted section."""

        nonlocal comparisons          # Allow the comparison counter to update.

        left = arr[lo:mid]            # Copy the left half.
        right = arr[mid:hi]           # Copy the right half.

        merged = []                   # Stores the combined sorted elements.
        i = j = 0                     # Track positions in both halves.

        # Compare the first unused element from each half.
        while i < len(left) and j < len(right):
            comparisons += 1

            # Build a temporary view of the current sorting state.
            view = arr[:lo] + merged + left[i:] + right[j:] + arr[hi:]

            roles = ["idle"] * n

            # Mark elements that have already been merged.
            for k in range(lo, lo + len(merged)):
                roles[k] = "merged"

            # Identify the positions of the remaining elements.
            li = lo + len(merged)
            ri = li + (len(left) - i)

            for k in range(li, ri):
                roles[k] = "left"

            for k in range(ri, hi):
                roles[k] = "right"

            # Highlight the two elements currently being compared.
            roles[li] = roles[ri] = "cmp"

            a, b = left[i], right[j]

            # Use <= to preserve stability when timestamps are equal.
            take_left = a["submitted_at"] <= b["submitted_at"]

            winner = a if take_left else b

            # Explain when two submissions have identical timestamps.
            tie = " (tie → left item wins, so arrival order is kept)" \
                if a["submitted_at"] == b["submitted_at"] else ""

            snap(view, roles,
                 f"**Compare** {a['student_id']} ({a['submitted_at']:%H:%M:%S}) vs "
                 f"{b['student_id']} ({b['submitted_at']:%H:%M:%S}) → "
                 f"{winner['student_id']} was submitted earlier{tie}, so it moves next.")

            # Move the earlier submission into the merged list.
            if take_left:
                merged.append(a)
                i += 1
            else:
                merged.append(b)
                j += 1

        # Copy any remaining elements from either half.
        merged += left[i:]
        merged += right[j:]

        arr[lo:hi] = merged             # Replace the original section.

        # Display the completed merge in green.
        roles = ["idle"] * n

        for k in range(lo, hi):
            roles[k] = "merged"

        snap(arr, roles,
             f"**Merged** positions {lo + 1}–{hi}: this block is now in order.")

    # ------------------------------------------------------------------------
    # SORTING DRIVER
    # ------------------------------------------------------------------------

    # Display the initial queue before sorting begins.
    snap(arr, ["idle"] * n,
         "**Start.** New submissions arrive at the bottom of the queue, so the queue may be out of order."
         if n else "The queue is empty.")

    merge_sort(0, n)                   # Begin recursive sorting.

    # Display the final sorted queue.
    snap(arr, ["sorted"] * n,
         f"**Done!** The queue is ordered earliest → latest using {comparisons} comparison(s)."
         if n else "Nothing to sort. Add a submission!")

    return arr, frames


# ----------------------------------------------------------------------------
# 3. DATA HELPERS
# ----------------------------------------------------------------------------

def random_record():
    """Generate a fake submission within 48 hours of the deadline."""

    sid = str(random.randint(20000000, 29999999))  # Generate an 8-digit ID.

    # Generate a random submission time before the deadline.
    when = DEADLINE - timedelta(seconds=random.randint(0, 48 * 3600))

    assignment = random.choice(["A1", "A2", "A3", "Lab4"])

    return {
        "student_id": sid,
        "submitted_at": when,
        "file_name": f"{sid}_{assignment}.py"
    }


def validate_manual(student_id, ts_text, file_name):
    """Validate manually entered submission information."""

    student_id = (student_id or "").strip()
    file_name = (file_name or "").strip()
    ts_text = (ts_text or "").strip()

    # Validate the student ID.
    if not student_id.isalnum() or len(student_id) > 15:
        return None, "❌ Student ID must be 1–15 letters/digits (e.g. 20123456)."

    # Validate the file name.
    if not file_name or len(file_name) > 60 or "." not in file_name:
        return None, "❌ File name must include an extension, e.g. `a1_solution.py`."

    # Use the current time if the timestamp field is empty.
    if ts_text == "":
        when = datetime.now().replace(microsecond=0)
    else:
        try:
            when = datetime.strptime(ts_text, TIME_FMT)
        except ValueError:
            return None, f"❌ Time must look like `2026-12-10 14:30:00` (got `{ts_text}`)."

    return {
        "student_id": student_id,
        "submitted_at": when,
        "file_name": file_name
    }, None


# ----------------------------------------------------------------------------
# 4. QUEUE RENDERING
# ----------------------------------------------------------------------------

# Background colours for each animation state.
COLORS = {
    "idle": "#eceff1",
    "left": "#bbdefb",
    "right": "#ffe0b2",
    "cmp": "#fff176",
    "merged": "#c8e6c9",
    "sorted": "#a5d6a7"
}


def render_frame(frame):
    """Convert an animation frame into coloured HTML bars."""

    items, roles = frame["items"], frame["roles"]

    if not items:
        return "<p style='padding:12px'>The queue is empty. Add a submission to begin.</p>"

    # Calculate the timestamp range to scale the bars.
    times = [r["submitted_at"].timestamp() for r in items]
    lo, span = min(times), (max(times) - min(times)) or 1

    rows = []

    for pos, (rec, role) in enumerate(zip(items, roles), start=1):

        # Scale bar length according to submission time.
        width = 15 + 85 * (rec["submitted_at"].timestamp() - lo) / span

        # Highlight the two elements currently being compared.
        border = "3px solid #f9a825" if role == "cmp" else "1px solid #b0bec5"

        rows.append(
            f"<div style='display:flex;align-items:center;gap:8px;margin:3px 0;color:#222;"
            f"font-family:monospace;font-size:13px'>"
            f"<span style='width:26px;text-align:right'>{pos}</span>"
            f"<div style='width:{width:.0f}%;background:{COLORS[role]};border:{border};"
            f"border-radius:6px;padding:4px 8px;white-space:nowrap;overflow:hidden;"
            f"transition:all .3s'>"
            f"{rec['student_id']} · {rec['submitted_at']:%m-%d %H:%M:%S} · {rec['file_name']}"
            f"</div></div>"
        )

    return "".join(rows)


def queue_table(queue):
    """Convert the sorted queue into ranked Dataframe rows."""

    return [
        [i, r["student_id"], f"{r['submitted_at']:{TIME_FMT}}", r["file_name"]]
        for i, r in enumerate(queue, start=1)
    ]


# ----------------------------------------------------------------------------
# 5. GRADIO CALLBACKS
# ----------------------------------------------------------------------------

# All queue-changing callbacks return these 7 outputs in this exact order:
# queue_state, frames_state, step, view, explain, table, status

def run(records, status=""):
    """Sort the queue, save animation frames, and reset the playback position."""

    result, frames = merge_sort_with_steps(records)

    return (
        result,
        frames,
        gr.update(maximum=max(len(frames) - 1, 1), value=0),
        render_frame(frames[0]),
        frames[0]["msg"],
        queue_table(result),
        status
    )


def init():
    """Load 6 random submissions when the application starts."""

    return run(
        [random_record() for _ in range(6)],
        "Loaded 6 sample submissions. Press ▶ Play to watch the sort!"
    )


def add_random(queue, count):
    """Generate and add random submissions to the existing queue."""

    count = int(count)

    # Prevent the queue from exceeding its maximum size.
    if len(queue) + count > MAX_QUEUE:
        return (gr.skip(),) * 6 + ("❌ Queue limit is 30 submissions.",)

    new = [random_record() for _ in range(count)]

    # Add new submissions to the bottom before sorting again.
    return run(
        queue + new,
        f"✅ Added {count} submission(s). Press ▶ Play to see them placed."
    )


def add_manual(queue, student_id, ts_text, file_name):
    """Validate and add one manually entered submission."""

    if len(queue) >= MAX_QUEUE:
        return (gr.skip(),) * 6 + ("❌ Queue limit is 30 submissions.",)

    rec, err = validate_manual(student_id, ts_text, file_name)

    # Display an error without changing the current queue.
    if err:
        return (gr.skip(),) * 6 + (err,)

    return run(
        queue + [rec],
        "✅ Submission added. Press ▶ Play to see it placed."
    )


def reset():
    """Clear all submissions from the queue."""

    return run([], "Queue cleared.")


def show(frames, idx):
    """Display the animation frame selected by the slider."""

    f = frames[min(int(idx), len(frames) - 1)]

    return render_frame(f), f["msg"]


def tick(frames, idx):
    """Advance the animation by one frame when the timer activates."""

    if idx >= len(frames) - 1:
        return idx, gr.Timer(active=False)

    return idx + 1, gr.Timer(active=True)


def play(frames, idx):
    """Start playback and restart from the beginning if already finished."""

    return (
        0 if idx >= len(frames) - 1 else idx,
        gr.Timer(active=True)
    )


# ----------------------------------------------------------------------------
# 6. USER INTERFACE
# ----------------------------------------------------------------------------

# Colour legend displayed above the sorting animation.
LEGEND = (
    "<span style='background:#bbdefb;padding:2px 8px;border-radius:4px;color:#222'>left half</span> "
    "<span style='background:#ffe0b2;padding:2px 8px;border-radius:4px;color:#222'>right half</span> "
    "<span style='background:#fff176;padding:2px 8px;border-radius:4px;color:#222'>being compared</span> "
    "<span style='background:#c8e6c9;padding:2px 8px;border-radius:4px;color:#222'>merged (in order)</span> "
    "<span style='background:#a5d6a7;padding:2px 8px;border-radius:4px;color:#222'>final queue</span>"
)


# ------------------------------------------------------------------------
# BUILD GRADIO APPLICATION
# ------------------------------------------------------------------------

with gr.Blocks(title="TA Grading Queue Organizer") as demo:

    # Store queue information and animation frames for each session.
    queue_state = gr.State([])
    frames_state = gr.State([])

    gr.Markdown(
        "# 📚 TA Grading Queue Organizer\n"
        "Submissions must be graded **in the order they were submitted**. "
        "Add submissions, then watch **Merge Sort** put the queue in order.\n\n"
        "**How to use:** 1) Add submissions → 2) press **▶ Play** (or drag the step slider) → "
        "3) read the explanation under the animation. Bar length = how late the submission was."
    )

    gr.HTML(LEGEND)

    with gr.Row():

        # --------------------------------------------------------------------
        # LEFT COLUMN: QUEUE CONTROLS
        # --------------------------------------------------------------------

        with gr.Column(scale=1):

            n_new = gr.Slider(
                1, 5, value=1, step=1,
                label="How many random submissions?"
            )

            btn_add = gr.Button(
                "➕ Add random submission(s)",
                variant="primary"
            )

            # Manual submission entry form.
            with gr.Accordion("Add one manually", open=False):

                sid = gr.Textbox(
                    label="Student ID",
                    placeholder="20123456"
                )

                ts = gr.Textbox(
                    label="Submitted at (blank = now)",
                    placeholder=TIME_FMT
                )

                fname = gr.Textbox(
                    label="File name",
                    placeholder="a1_solution.py"
                )

                btn_manual = gr.Button("Add submission")

            btn_reset = gr.Button("🗑️ Clear queue")

            status = gr.Markdown()

        # --------------------------------------------------------------------
        # RIGHT COLUMN: SORTING ANIMATION
        # --------------------------------------------------------------------

        with gr.Column(scale=2):

            explain = gr.Markdown()
            view = gr.HTML()

            step = gr.Slider(
                0, 1, value=0, step=1,
                label="Step"
            )

            with gr.Row():

                btn_prev = gr.Button("⏮ Prev")
                btn_play = gr.Button("▶ Play", variant="primary")
                btn_pause = gr.Button("⏸ Pause")
                btn_next = gr.Button("Next ⏭")

            speed = gr.Slider(
                0.1, 2.0, value=0.6, step=0.1,
                label="Seconds per step"
            )

    # Display the final sorted grading queue.
    gr.Markdown("### Final grading queue (grade from the top)")

    table = gr.Dataframe(
        headers=["Rank", "Student ID", "Submitted at", "File"],
        interactive=False
    )

    # Timer controls automatic animation playback.
    timer = gr.Timer(0.6, active=False)

    # Shared outputs for callbacks that rebuild the queue.
    OUT = [
        queue_state,
        frames_state,
        step,
        view,
        explain,
        table,
        status
    ]

    # ------------------------------------------------------------------------
    # EVENT CONNECTIONS
    # ------------------------------------------------------------------------

    demo.load(init, None, OUT)

    # Queue management buttons.
    btn_add.click(add_random, [queue_state, n_new], OUT)
    btn_manual.click(add_manual, [queue_state, sid, ts, fname], OUT)
    btn_reset.click(reset, None, OUT)

    # Update the animation when the slider changes.
    step.change(show, [frames_state, step], [view, explain])

    # Manual animation controls.
    btn_prev.click(
        lambda s: max(s - 1, 0),
        step,
        step
    )

    btn_next.click(
        lambda f, s: min(s + 1, len(f) - 1),
        [frames_state, step],
        step
    )

    # Start, pause, and control automatic playback.
    btn_play.click(play, [frames_state, step], [step, timer])

    btn_pause.click(
        lambda: gr.Timer(active=False),
        None,
        timer
    )

    timer.tick(tick, [frames_state, step], [step, timer])

    # Update playback speed without restarting the application.
    speed.change(
        lambda v: gr.Timer(value=v),
        speed,
        timer
    )


# ----------------------------------------------------------------------------
# 7. APPLICATION ENTRY POINT
# ----------------------------------------------------------------------------

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0")

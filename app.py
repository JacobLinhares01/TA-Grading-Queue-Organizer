# Jacob Linhares
# V1.00
#
# Personal Note for me:
# V_  means what version of the script I am on / how many times I've altered it
# .__ means how many scripts are connected with it
#
# How this script is laid out:
# 1) The algorithm, this is the merge sort that also records a frame for every step
# 2) Data helpers, these make fake submissions and check the manual input
# 3) Rendering, this turns a frame into the colored bars and the final table
# 4) Gradio callbacks, these are the functions that run when a button, slider or timer is used
# 5) User interface, this is the page layout and where each button is connected to a callback
#
# The most important idea in this script:
# The sort only runs ONCE, right when the queue changes, and it saves every step as a frame.
# The animation is then just showing frame number N,
# so Play / Pause / Prev / Next only change N and never run the sort again.

import random
from datetime import datetime, timedelta

import gradio as gr

# TIME_FMT:
# The format used to read and show every timestamp
# example: 2026-12-10 14:30:00
#
# MAX_QUEUE:
# The most submissions allowed in the queue at one time,
# keeps the animation readable
#
# DEADLINE:
# The fake due date, the random sample submissions are generated
# in the 48 hours before this time
TIME_FMT = "%Y-%m-%d %H:%M:%S"
MAX_QUEUE = 30
DEADLINE = datetime(2026, 12, 10, 23, 59, 0)


# ----------------------------------------------------------------------------
# 1. ALGORITHM: merge sort that also records "frames" for the visualization
# ----------------------------------------------------------------------------
def merge_sort_with_steps(records):
    # Merge sort in simple terms:
    # 1) Split the list in half
    # 2) Sort each half (by splitting those halves again until only 1 item is left)
    # 3) Merge the two sorted halves back together into one sorted list
    #
    # It always takes about n log n steps, no matter how messy the queue starts out.
    #
    # Variables used in this function:
    #
    # arr:
    # A copy of the records that we sort in place,
    # we copy it so the list that was passed in is never changed.
    #
    # n:
    # How many submissions are in the queue.
    #
    # frames:
    # Every animation step gets saved in here as a dictionary (items, roles, msg).
    #
    # comparisons:
    # Counts how many times two submissions were compared,
    # shown in the final "Done!" message.
    arr = list(records)
    n = len(arr)
    frames = []
    comparisons = 0

    # This function saves one animation frame
    def snap(view, roles, msg):
        # We copy the lists with list() so later changes to arr and roles
        # can't change the frames that were already saved
        frames.append({"items": list(view), "roles": list(roles), "msg": msg})

    # This function splits the list in half and sorts each half (the "divide" part)
    def merge_sort(lo, hi):
        """Sort arr[lo:hi] (hi is exclusive)."""
        # Base case:
        # a block with 0 or 1 items is already sorted, so there is nothing to do
        # this is what stops the splitting from going on forever
        if hi - lo <= 1:
            return

        # Find the middle of this block (integer division so it is a whole number)
        mid = (lo + hi) // 2

        # Color the left half blue and the right half orange
        # then save a frame so the split can be seen in the animation
        roles = ["idle"] * n
        for k in range(lo, mid):
            roles[k] = "left"
        for k in range(mid, hi):
            roles[k] = "right"
        snap(arr, roles, f"**Split** positions {lo + 1}–{hi} into a left half "
                         f"({mid - lo} item(s)) and a right half ({hi - mid} item(s)).")
         # divide and sort left half
        merge_sort(lo, mid)
        # divide and sort right half
        merge_sort(mid, hi)         

        # Both halves are sorted now, so we can combine them into one sorted block
        merge(lo, mid, hi)              

    # This function merges two sorted halves into one sorted block (the "combine" part)
    def merge(lo, mid, hi):
        """Merge the two sorted runs arr[lo:mid] and arr[mid:hi]."""
        # nonlocal lets us change the comparisons counter that lives in the outer function
        nonlocal comparisons

        # left and right:
        # Copies of the two sorted halves we are merging
        #
        # merged:
        # The new block we build one item at a time
        #
        # i and j:
        # Point to the next unused item in left (i) and in right (j)
        left, right = arr[lo:mid], arr[mid:hi]
        merged = []
        i = j = 0

        # Keep going while BOTH halves still have items left
        # each loop we compare the front item of each half and take the one submitted earlier
        while i < len(left) and j < len(right):
            comparisons += 1

            # Build a view that is always a valid permutation of the queue:
            # already-merged items, then what is left of each half.
            # This makes sure no submission ever disappears from the screen during the animation
            view = arr[:lo] + merged + left[i:] + right[j:] + arr[hi:]

            # Work out which positions on screen belong to which group so they can be colored
            roles = ["idle"] * n
            for k in range(lo, lo + len(merged)):
                roles[k] = "merged"
                
            # position of the left head
            li = lo + len(merged)                    
            # position of the right head
            ri = li + (len(left) - i)                
            for k in range(li, ri):
                roles[k] = "left"
            for k in range(ri, hi):
                roles[k] = "right"

            # Highlight the two items that are being compared right now
            roles[li] = roles[ri] = "cmp"

            # a is the front of the left half, b is the front of the right half
            a, b = left[i], right[j]

            # "<=" (not "<") takes from the left on ties -> merge sort is STABLE
            # meaning if two submissions have the exact same time they stay in the order they arrived
            take_left = a["submitted_at"] <= b["submitted_at"]
            winner = a if take_left else b

            # Only adds the tie message if the two times were exactly equal
            tie = " (tie → left item wins, so arrival order is kept)" \
                if a["submitted_at"] == b["submitted_at"] else ""

            snap(view, roles,
                 f"**Compare** {a['student_id']} ({a['submitted_at']:%H:%M:%S}) vs "
                 f"{b['student_id']} ({b['submitted_at']:%H:%M:%S}) → "
                 f"{winner['student_id']} was submitted earlier{tie}, so it moves next.")

            # Move the winner into the merged block
            # then move that half's pointer forward so we look at its next item
            if take_left:
                merged.append(a)
                i += 1
            else:
                merged.append(b)
                j += 1

        # One side ran out of items, so copy the rest of the other side
        # (they are already sorted, and only one of these two lines will actually add anything)
        merged += left[i:]
        merged += right[j:]

        # Write the finished block back into the main list
        arr[lo:hi] = merged

        # Save a frame where the whole block is green to show it is now in order
        roles = ["idle"] * n
        for k in range(lo, hi):
            roles[k] = "merged"
        snap(arr, roles, f"**Merged** positions {lo + 1}–{hi}: this block is now in order.")

    # Now that the helper functions are set up, this is where the sort actually runs
    #
    # First frame:
    # shows the queue as it starts (or says it is empty)
    #
    # Then we run merge_sort on the whole list (position 0 to n)
    #
    # Last frame:
    # shows the final queue with how many comparisons it took (or says there was nothing to sort)
    snap(arr, ["idle"] * n,
         "**Start.** New submissions arrive at the bottom of the queue, so the queue may be out of order."
         if n else "The queue is empty.")
    merge_sort(0, n)
    snap(arr, ["sorted"] * n,
         f"**Done!** The queue is ordered earliest → latest using {comparisons} comparison(s)."
         if n else "Nothing to sort. Add a submission!")
    return arr, frames


# ----------------------------------------------------------------------------
# 2. DATA HELPERS
# ----------------------------------------------------------------------------

# This function makes one fake submission so the queue has something to sort
def random_record():
    """Generate one fake submission within the 48 hours before the deadline."""
    # A random 8 digit number is used as the student ID
    sid = str(random.randint(20000000, 29999999))

    # Pick a random time between the deadline and 48 hours before it
    when = DEADLINE - timedelta(seconds=random.randint(0, 48 * 3600))

    # Pick a random assignment name to build the file name with
    assignment = random.choice(["A1", "A2", "A3", "Lab4"])
    return {"student_id": sid, "submitted_at": when,
            "file_name": f"{sid}_{assignment}.py"}


# This function checks what was typed into the manual form
def validate_manual(student_id, ts_text, file_name):
    """Return (record, None) if valid, else (None, error message)."""
    # It returns two things, the record and an error message
    # if the input is good the error is None, if it is bad the record is None
    # this lets the code that calls it just check "if err:" instead of using try / except
    #
    # The `or ""` is there because an empty textbox can give us None
    # and .strip() would crash on None.
    # .strip() removes any extra spaces from the start and end.
    student_id = (student_id or "").strip()
    file_name = (file_name or "").strip()
    ts_text = (ts_text or "").strip()

    # Student ID check:
    # isalnum() means only letters and numbers (it is also False for an empty string,
    # so this catches a blank ID too), and it can't be longer than 15 characters
    if not student_id.isalnum() or len(student_id) > 15:
        return None, "❌ Student ID must be 1–15 letters/digits (e.g. 20123456)."

    # File name check:
    # it can't be empty, can't be over 60 characters, and needs a "." for the extension
    if not file_name or len(file_name) > 60 or "." not in file_name:
        return None, "❌ File name must include an extension, e.g. `a1_solution.py`."

    # Time check:
    # if the box is blank we use the current time (microseconds removed so it looks clean)
    # otherwise we try to read the text using TIME_FMT
    if ts_text == "":
        when = datetime.now().replace(microsecond=0)
    else:
        try:
            when = datetime.strptime(ts_text, TIME_FMT)
        except ValueError:
            # strptime crashes with a ValueError if the text doesn't match the format
            return None, f"❌ Time must look like `2026-12-10 14:30:00` (got `{ts_text}`)."

    # Everything passed, so build the record and return it with no error
    return {"student_id": student_id, "submitted_at": when, "file_name": file_name}, None


# ----------------------------------------------------------------------------
# 3. RENDERING
# ----------------------------------------------------------------------------

# COLORS:
# The background color of each bar depending on its role,
# the role names come from the algorithm above
# idle = not involved, left / right = the two halves, cmp = being compared,
# merged = already in order, sorted = the final queue
COLORS = {"idle": "#eceff1", "left": "#bbdefb", "right": "#ffe0b2",
          "cmp": "#fff176", "merged": "#c8e6c9", "sorted": "#a5d6a7"}


# This function turns one frame into HTML, with one bar for each submission
def render_frame(frame):
    # Get the items and their roles out of the frame
    items, roles = frame["items"], frame["roles"]

    # If the queue is empty there are no bars to draw, so show a message instead
    if not items:
        return "<p style='padding:12px'>The queue is empty. Add a submission to begin.</p>"

    # Bar length depends on how late the submission is
    # lo is the earliest time in the queue and span is the gap between the earliest and latest
    # "or 1" is there so we never divide by zero when every submission has the same time
    times = [r["submitted_at"].timestamp() for r in items]
    lo, span = min(times), (max(times) - min(times)) or 1
    rows = []

    # Build one row for each submission (pos starts at 1 so the numbers start at 1 instead of 0)
    for pos, (rec, role) in enumerate(zip(items, roles), start=1):
        # The earliest submission gets a 15% wide bar and the latest gets 100%
        # the 15% minimum makes sure the text always fits inside the bar
        width = 15 + 85 * (rec["submitted_at"].timestamp() - lo) / span

        # The two items being compared get a thick gold border so they stand out
        border = "3px solid #f9a825" if role == "cmp" else "1px solid #b0bec5"

        rows.append(
            f"<div style='display:flex;align-items:center;gap:8px;margin:3px 0;color:#222;"
            f"font-family:monospace;font-size:13px'>"
            f"<span style='width:26px;text-align:right'>{pos}</span>"
            f"<div style='width:{width:.0f}%;background:{COLORS[role]};border:{border};"
            f"border-radius:6px;padding:4px 8px;white-space:nowrap;overflow:hidden;"
            f"transition:all .3s'>"
            f"{rec['student_id']} · {rec['submitted_at']:%m-%d %H:%M:%S} · {rec['file_name']}"
            f"</div></div>")

    # Join all the rows together into one string of HTML
    return "".join(rows)


# This function turns the sorted queue into rows for the table at the bottom of the page
def queue_table(queue):
    # Rank starts at 1 so the top of the table is the first one to grade
    return [[i, r["student_id"], f"{r['submitted_at']:{TIME_FMT}}", r["file_name"]]
            for i, r in enumerate(queue, start=1)]


# ----------------------------------------------------------------------------
# 4. GRADIO CALLBACKS
# Every "queue changing" callback returns the same 7 outputs (see OUT below).
# ----------------------------------------------------------------------------
# The 7 outputs have to be returned in this exact order:
# 1) queue_state   - the sorted queue
# 2) frames_state  - the animation frames
# 3) step          - the step slider
# 4) view          - the colored bars
# 5) explain       - the text explaining the current step
# 6) table         - the final queue table
# 7) status        - the success / error message


# This function sorts the records, saves the new queue and frames, then jumps back to step 0
def run(records, status=""):
    """Sort `records`, store the new queue + frames, jump to step 0."""
    result, frames = merge_sort_with_steps(records)
    return (result, frames,
            # Resize the step slider to fit the new number of frames and rewind it to 0
            # the maximum is at least 1 because a slider needs a range bigger than 0
            gr.update(maximum=max(len(frames) - 1, 1), value=0),
            render_frame(frames[0]), frames[0]["msg"],
            queue_table(result), status)


# This function runs when the page first loads, it starts the queue with 6 random submissions
def init():
    return run([random_record() for _ in range(6)],
               "Loaded 6 sample submissions. Press ▶ Play to watch the sort!")


# This function adds random submissions to the queue and then sorts it again
def add_random(queue, count):
    # The slider can give us a decimal number, so we turn it into a whole number
    count = int(count)

    # Check that adding these wouldn't go over the queue limit
    # gr.skip() means "leave this output alone", so only the status message changes
    if len(queue) + count > MAX_QUEUE:
        return (gr.skip(),) * 6 + (f"❌ Queue limit is {MAX_QUEUE} submissions.",)

    # New submissions go on the END of the queue like real arrivals would
    # then merge sort puts them in the right spot
    new = [random_record() for _ in range(count)]
    return run(queue + new, f"✅ Added {count} submission(s). Press ▶ Play to see them placed.")


# This function adds the submission typed into the manual form (if it is valid)
def add_manual(queue, student_id, ts_text, file_name):
    # Same queue limit check as above
    if len(queue) >= MAX_QUEUE:
        return (gr.skip(),) * 6 + (f"❌ Queue limit is {MAX_QUEUE} submissions.",)

    # Check the input, if there is an error we leave everything alone
    # and only show the error message
    rec, err = validate_manual(student_id, ts_text, file_name)
    if err:
        return (gr.skip(),) * 6 + (err,)

    # Input was good, add it to the end of the queue and sort again
    return run(queue + [rec], "✅ Submission added. Press ▶ Play to see it placed.")


# This function clears the queue
def reset():
    # run() already knows how to handle an empty list
    # it shows the "queue is empty" frame
    return run([], "Queue cleared.")


# This function shows the frame at the slider position
def show(frames, idx):
    # min() makes sure the index can never go past the last frame
    f = frames[min(int(idx), len(frames) - 1)]
    return render_frame(f), f["msg"]


# This function is called by the timer every time it ticks while playing
def tick(frames, idx):
    # If we are on the last frame, stop the timer
    if idx >= len(frames) - 1:
        return idx, gr.Timer(active=False)

    # Otherwise move to the next frame and keep the timer running
    return idx + 1, gr.Timer(active=True)


# This function starts the animation
def play(frames, idx):
    # If we are already at the end, start over from the first frame
    # otherwise carry on from where we are, then turn the timer on
    return (0 if idx >= len(frames) - 1 else idx), gr.Timer(active=True)


# ----------------------------------------------------------------------------
# 5. USER INTERFACE
# ----------------------------------------------------------------------------

# LEGEND:
# The color key shown above the animation,
# the colors here match the COLORS dictionary in the rendering section
LEGEND = ("<span style='background:#bbdefb;padding:2px 8px;border-radius:4px;color:#222'>left half</span> "
          "<span style='background:#ffe0b2;padding:2px 8px;border-radius:4px;color:#222'>right half</span> "
          "<span style='background:#fff176;padding:2px 8px;border-radius:4px;color:#222'>being compared</span> "
          "<span style='background:#c8e6c9;padding:2px 8px;border-radius:4px;color:#222'>merged (in order)</span> "
          "<span style='background:#a5d6a7;padding:2px 8px;border-radius:4px;color:#222'>final queue</span>")

with gr.Blocks(title="TA Grading Queue Organizer") as demo:
    # gr.State:
    # Stores data for the current user that isn't shown directly on the page
    #
    # queue_state:
    # The current sorted queue of submissions
    #
    # frames_state:
    # The animation frames for the current queue
    queue_state = gr.State([])
    frames_state = gr.State([])

    gr.Markdown(
        "# 📚 TA Grading Queue Organizer\n"
        "Submissions must be graded **in the order they were submitted**. "
        "Add submissions, then watch **Merge Sort** put the queue in order.\n\n"
        "**How to use:** 1) Add submissions → 2) press **▶ Play** (or drag the step slider) → "
        "3) read the explanation under the animation. Bar length = how late the submission was.")
    gr.HTML(LEGEND)

    with gr.Row():
        # Left column:
        # The controls for changing the queue (random add, manual add, and clear)
        with gr.Column(scale=1):
            n_new = gr.Slider(1, 5, value=1, step=1, label="How many random submissions?")
            btn_add = gr.Button("➕ Add random submission(s)", variant="primary")
            with gr.Accordion("Add one manually", open=False):
                sid = gr.Textbox(label="Student ID", placeholder="20123456")
                ts = gr.Textbox(label="Submitted at (blank = now)", placeholder=TIME_FMT)
                fname = gr.Textbox(label="File name", placeholder="a1_solution.py")
                btn_manual = gr.Button("Add submission")
            btn_reset = gr.Button("🗑️ Clear queue")
            # status is where the success and error messages show up
            status = gr.Markdown()

        # Right column:
        # The animation and the controls for playing it
        #
        # explain:
        # Plain-English text describing the current step
        #
        # view:
        # The colored bars for the current step
        #
        # step:
        # The slider that picks which frame is shown
        with gr.Column(scale=2):
            explain = gr.Markdown()
            view = gr.HTML()
            step = gr.Slider(0, 1, value=0, step=1, label="Step")
            with gr.Row():
                btn_prev = gr.Button("⏮ Prev")
                btn_play = gr.Button("▶ Play", variant="primary")
                btn_pause = gr.Button("⏸ Pause")
                btn_next = gr.Button("Next ⏭")
            speed = gr.Slider(0.1, 2.0, value=0.6, step=0.1, label="Seconds per step")

    gr.Markdown("### Final grading queue (grade from the top)")
    table = gr.Dataframe(headers=["Rank", "Student ID", "Submitted at", "File"],
                         interactive=False)

    # timer:
    # This is what makes Play work, every tick moves the step slider forward by one
    # it starts turned off and the Play button turns it on
    timer = gr.Timer(0.6, active=False)

    # OUT:
    # The list of outputs that every callback which changes the queue returns to
    # the order here has to match the order the callbacks return them in (see the callbacks section)
    OUT = [queue_state, frames_state, step, view, explain, table, status]

    # Connecting the events to the callbacks
    # The format is: trigger.event(function, inputs, outputs)
    #
    # When the page loads, start with the sample queue
    demo.load(init, None, OUT)
    btn_add.click(add_random, [queue_state, n_new], OUT)
    btn_manual.click(add_manual, [queue_state, sid, ts, fname], OUT)
    btn_reset.click(reset, None, OUT)

    # Whenever the step slider changes (dragging it, Prev / Next, or the timer) redraw the frame
    step.change(show, [frames_state, step], [view, explain])

    # Prev and Next just move the slider by one
    # max() stops it going below 0, min() stops it going past the last frame
    btn_prev.click(lambda s: max(s - 1, 0), step, step)
    btn_next.click(lambda f, s: min(s + 1, len(f) - 1), [frames_state, step], step)

    # Play turns the timer on, Pause turns it off, and every tick moves to the next step
    btn_play.click(play, [frames_state, step], [step, timer])
    btn_pause.click(lambda: gr.Timer(active=False), None, timer)
    timer.tick(tick, [frames_state, step], [step, timer])

    # Changing the speed slider changes how fast the timer ticks, even while playing
    speed.change(lambda v: gr.Timer(value=v), speed, timer)

if __name__ == "__main__":
    # NOTE: build_ui() is not defined anywhere in this file, so this line will crash with a NameError.
    # The Blocks object is called demo, so this should be demo.launch(server_name="0.0.0.0")
    build_ui().launch(server_name="0.0.0.0")

# 📥 TA Grading Queue Organizer

## Chosen Problem
**Problem 1 – TA Grading Queue Organizer.** Student submissions (`student_id`, `submitted_at`, `file_name`) arrive over time and a TA must grade them **earliest first**. The user can add submissions (random, by hand, or sample data) and the app keeps the queue ordered by submission time, animating how items move.

## Chosen Algorithm
**Merge Sort** (implemented by hand in `app.py`, function `merge_sort_trace`; no `sorted()`, `.sort()`, `min()`/`max()` is used for sorting).

**Why it fits**
- Grading order must be *fair*: two submissions with the same timestamp must stay in the order they arrived. Merge Sort is **stable** (ties go to the left item using `<=`); Quick Sort is not.
- Guaranteed **O(n log n)** time in best, average and worst cases, so a queue that is already sorted or in reverse order is never slow.
- Easy to animate: *split → compare → merge* are three clear visual steps a non-expert can follow.

**Assumptions / preconditions**
- Merge Sort needs **no pre-sorted input**. The only requirement is that every record has a valid, comparable timestamp.
- The app enforces this at input time: IDs must be 8 digits, time must parse as `YYYY-MM-DD HH:MM[:SS]`, file name must have an allowed extension (`.py .ipynb .pdf .zip .txt .docx`). Invalid records are rejected with a message and never reach the sort.
- Data types: the queue is a Python **list of dicts**; timestamps are stored as strings and compared as `datetime` objects. Max queue size is 40 (keeps the animation readable).

**What the user sees (legend)**
| Colour | Meaning |
|---|---|
| 🔵 Blue | Left half of the range being split/merged |
| 🟠 Orange | Right half of the range |
| 🟡 Yellow | The two items being compared right now |
| 🟢 Green | Items already merged into a sorted run (all green at the end) |
| Faded | Not involved in the current step |

Each row also has a purple **bar = submission time** (short bar = early). A fully sorted queue looks like a staircase.

## Demo
> 📸 *Add your screenshot / GIF / video here, e.g.* `![demo](demo.gif)`
> *(Include at least one full run: add submissions → sort → animation.)*

## Problem Breakdown & Computational Thinking

**Flowchart**
```mermaid
flowchart TD
    A([Start]) --> B[User adds submission: random / by hand / sample data]
    B --> C{Input valid?}
    C -- No --> D[Show helpful error message] --> B
    C -- Yes --> E[Append record to queue]
    E --> F{Auto-sort on, or user presses Sort?}
    F -- No --> G[Show unsorted queue] --> B
    F -- Yes --> H{Queue has 2+ items?}
    H -- No --> G
    H -- Yes --> I[Merge Sort: split the list in halves until size 1]
    I --> J[Merge two sorted halves: compare front items, take the earlier one]
    J --> K[Record a snapshot frame for each split / compare / merge]
    K --> L{More merges?}
    L -- Yes --> J
    L -- No --> M[Queue is sorted]
    M --> N[Animate frames in Gradio + show next student to grade]
    N --> B
```

**The four pillars**
- **Decomposition:** (1) validate + store a record, (2) split the queue into halves recursively, (3) merge two sorted halves by comparing their front items, (4) record a frame for the GUI, (5) render frames + explain the result.
- **Pattern recognition:** the same *split → sort each half → merge* pattern repeats at every level; inside a merge the same *compare fronts → take earlier → advance* step repeats until one half is empty.
- **Abstraction:** *Shown:* positions, student ID, time, file name, which items are compared, which halves are merging, running comparison count. *Hidden:* recursion stack, index variables, the temporary copies of the halves, `datetime` parsing.
- **Algorithm design (input → process → output):** Gradio inputs (buttons, textboxes, slider, checkbox) → validation → Merge Sort producing a sorted list + list of frames → HTML view with Play / Pause / Prev / Next / slider and a text summary ("Next to grade: …").

## Steps to Run (local)
```bash
git clone <YOUR-GITHUB-REPO-URL>
cd <repo-folder>
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:7860. **requirements.txt:** `gradio>=5.0,<7` (tested with Gradio 6.33, Python 3.12).

To run the tests: `python test_app.py` (or `pytest`).

## Render Link
🔗 **Live app:** `<PASTE YOUR RENDER URL HERE>`

Deploy settings on Render (Web Service): Build command `pip install -r requirements.txt` · Start command `python app.py` (the app reads Render's `PORT` automatically).

## Testing
Automated tests are in `test_app.py` (`sorted()` is used there **only** to check results). All passed when run.

| Test / input | Expected | Actual |
|---|---|---|
| Empty queue | Returns `[]`, no crash, friendly message | ✅ as expected |
| Single submission | Unchanged, 0 comparisons | ✅ |
| Two items in wrong order | Swapped | ✅ |
| Already sorted / reverse-sorted | Same sorted result | ✅ |
| Duplicate timestamps | Original arrival order kept (stable) | ✅ |
| Random lists of size 2, 3, 7, 16, 25, 40 | Equals `sorted()` result | ✅ |
| Input list is not modified | Original list unchanged | ✅ |
| Every animation frame | Contains the same students (nothing lost/duplicated); last frame all green | ✅ |
| Bad ID `123`, `abcdefgh` | Rejected: "must be exactly 8 digits" | ✅ |
| Bad time `tomorrow`, `2026-13-45 10:00` | Rejected with format hint | ✅ |
| Empty file name / `a.exe` | Rejected with message | ✅ |
| Same submission added twice | Rejected as duplicate | ✅ |
| Queue at 40 items | "Queue is full" message | ✅ |
| Auto-sort off, then **Sort queue** | Added at end, then sorted on button | ✅ |

> 📸 *Add screenshots of: a mid-animation frame, the final sorted queue, and one error message.*

## Author & Acknowledgment
- **Author:** `<YOUR NAME, student number>`
- **Libraries:** [Gradio](https://www.gradio.app/), Python standard library.
- **Algorithm reference:** course notes / lectures on Merge Sort. `<add any other sources>`
- **AI use (Level 4):** `<Edit to be honest and specific, e.g. "I used Claude to help generate the first version of app.py, the tests and README structure. I reviewed and tested all code, and understand how the merge step works.">`

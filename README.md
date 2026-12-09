# TA Grading Queue Organizer

## Chosen Problem
TAs must grade submissions in the order they were received. This app keeps a queue of submissions (`student_id`, `submitted_at`, `file_name`) ordered by submission time. When new submissions are added, it re-orders the queue and animates every step.

## Chosen Algorithm: Merge Sort 
### Why it fits
- Stable: if two submissions have the same timestamp, they keep their arrival order. That is the fair behaviour for a grading queue.
- Predictable: always O(n log n), no bad worst case.
- Assumptions: each record has a valid, datetime. No pre sorting is required.
- Preconditions and enforcement: timestamps must be `YYYY-MM-DD HH:MM:SS`. Manual entries are validated. Bad IDs, bad times, and missing file extensions give an error message, and the queue is capped at 30 items for readability. Randomly generated data is always valid.

**What the user sees**
Blue: left half being merged
Orange: right half being merged
Yellow: the two items being compared right now
Green: items already merged in order
Dark green: final sorted queue

Bar length shows how late a submission is, so a sorted queue looks like a staircase. A plain-English sentence under the animation explains every step.

## Demo
_Add screenshot / GIF / video here: `docs/demo.gif`_

## Problem Breakdown & Computational Thinking
```mermaid
flowchart TD
    A[User clicks Add submission - random or manual] --> B{Valid input and queue under 30?}
    B -- No --> C[Show error message]
    B -- Yes --> D[Append record to END of queue]
    D --> E[merge_sort_with_steps records frames]
    E --> F[Frames list + sorted queue saved in state]
    F --> G[User presses Play / Next / drags slider]
    G --> H[Render selected frame as coloured rows + explanation]
    F --> I[Show final ordered queue table]
```
- Decomposition:
      (1) generate or validate a record
      (2) append it
      (3) split the queue in halves recursively
      (4) merge two sorted halves by repeatedly comparing the front items
      (5) record a frame for each action
      (6) render frames and the final table
- Pattern recognition:
      the same split, sort halves, merge pattern repeats at every level. Inside a merge, compare two fronts then move the earlier one, repeats until a half is empty.
- Abstraction:
shown:
    current order, which halves are active, the compared pair, the merged part, and the comparison count.
Hidden:
    recursion stack details, index arithmetic, and the temporary copies of the halves.
- Algorithm design:
   input, validation, merge sort with recording, animated view, explanation text, and final table.

Data types: a queue is a Python `list` of `dict`s; `submitted_at` is a `datetime`. Data is generated randomly; new records always start at the end of the list.

## Steps to Run

## Render Link
_Paste your deployed link here._
Render settings: Build command `pip install -r requirements.txt`, Start command `python app.py` (the app reads Render's `PORT` variable automatically).

## Testing
Automated: `pytest` (8 tests, all passing). Manual UI tests: _fill in with your own screenshots._

| Test | Expected | Actual |
|---|---|---|
| Empty queue | Returns `[]`, "queue is empty" message | ✅ |
| Single item | Unchanged | ✅ |
| Already sorted | Unchanged | ✅ |
| Reverse sorted | Ascending by time | ✅ |
| Duplicate timestamps | Original order kept (stable) | ✅ |
| 50 random queues vs `sorted()` | Identical order, input list not modified | ✅ |
| Every animation frame | Is a permutation (no item lost or duplicated) | ✅ |
| Manual add: empty ID / bad date `10/12/2026` / `noextension` | Helpful error, queue unchanged | ✅ |
| Add past 30 items (UI) | "Queue limit" message | _verify in UI_ |

## Author & Acknowledgment
- Author: Jacob Linhares
- Libraries: [Gradio](https://www.gradio.app/), Python standard library.
- AI use (Level 4): _describe how you used Claude, e.g. "Claude generated the initial structure of app.py and tests; I reviewed, tested and modified …"_.
- Concept reference: VisuAlgo sorting visualizations.

# bwgrader_feedback_tool

Claude-assisted written feedback for **nbgrader** assignments on BW Jupyter.

---

## TL;DR

- The tool **never awards points**. nbgrader assertions do that.
- It adds a short, task-aware comment to the feedback students receive.
- The API key is read from the environment variable `auto_grading_key` and
  from nowhere else, so it cannot leak into feedback HTML.
- `review_function(...)` **never raises**, so an API outage cannot cost a
  student their marks.
- Install in a notebook with
  `%pip install git+https://github.com/YOUR-USERNAME/bwgrader_feedback_tool.git`
- `anthropic` is installed automatically as a declared dependency.

---

## Description

nbgrader grades an autograded cell in binary fashion: the cell runs cleanly
and the student receives the full points, or it raises and they receive
none. A printed score has no effect on the gradebook.

This tool therefore keeps the two concerns apart. Correctness is decided by
an ordinary `assert`. The model only writes prose about style, and its
output is appended to the feedback HTML.

### How it works

1. **The key lives in the container, not the notebook**

   On BW Jupyter, set the key under *Profile Management → Pass environment*
   with the key name `auto_grading_key`. It is injected into the autograding
   container. It is deliberately **absent** from interactive kernels, so
   `bwgrader check` reporting "no usable key" when you run it by hand is the
   expected result, not a fault.

2. **The review is advisory**

   `review_function` catches every failure path and returns a
   `ReviewResult` with `available=False`. Missing key, malformed key,
   network error, empty response and unreadable source are all covered by
   the test suite.

3. **The model is told what not to say**

   The system prompt states that correctness has already been verified and
   that notebook-level names such as `codon_table` exist. Without this the
   model invents `NameError` reports from reading a function in isolation.

---

## Installation

In a notebook cell:

```python
%pip install --quiet git+https://github.com/YOUR-USERNAME/bwgrader_feedback_tool.git
```

Use the `%pip` magic rather than `!pip`; the magic installs into the
kernel's own environment.

From a terminal:

```bash
pip install git+https://github.com/YOUR-USERNAME/bwgrader_feedback_tool.git
```

---

## Usage in a hidden test cell

```python
### BEGIN HIDDEN TESTS
from bwgrader import Task, review_function

# 1. Points. An ordinary nbgrader assertion decides the grade.
expected = {'*','Q','F','D','S','E','Y','V','I','W','A',
            'L','M','P','T','C','N','K','G','H','R'}
assert get_aminoacids() == expected, "Die Funktion liefert nicht alle Aminosäuren."

# 2. Feedback. Cannot raise, cannot change the grade.
review_function(
    get_aminoacids,
    Task(
        prompt=(
            "Schreiben Sie eine Funktion get_aminoacids(), welche durch "
            "geschickte Auswahl von Methoden eine nicht-redundante Liste "
            "von Aminosäuren aus dem Codon-Dictionary zurückgibt."
        ),
        focus="Mengen (set) zur Entfernung von Redundanz",
        criteria=[
            "Nutzt set() statt manueller Duplikatprüfung",
            "Kommt ohne explizite Schleife aus",
            "Kurz und lesbar",
        ],
    ),
).show()
### END HIDDEN TESTS
```

No key appears anywhere in the cell.

---

## Recommended workflow: review after grading

Putting the API key in the autograding container is a real exposure. nbgrader
executes student-submitted code there, so a student can print `os.environ` and
read the key. The `batch` sub-command avoids this by reviewing submissions
*after* grading, from your own environment:

```bash
nbgrader autograde Blatt_3                              # assertions award the points
export auto_grading_key='sk-ant-...'                    # your shell, not the container
bwgrader batch --assignment Blatt_3 --tasks blatt_3.json
nbgrader generate_feedback Blatt_3                      # comments appear in the HTML
```

Student code never runs in a process that holds the key. Test cells stay pure
assertions, so no package install and no network access is needed during
grading.

The task file maps nbgrader solution cell ids to descriptions:

```json
{
  "L3_1": {
    "prompt": "Schreiben Sie eine Funktion get_aminoacids(), ...",
    "focus": "Mengen (set) zur Entfernung von Redundanz",
    "criteria": ["Nutzt set() statt manueller Duplikatprüfung",
                 "Kommt ohne explizite Schleife aus"]
  }
}
```

Useful flags:

| Flag | Effect |
| --- | --- |
| `--dry-run` | Print the reviews without writing to the gradebook |
| `--student s1` | Review one student, for a first test run |
| `--overwrite` | Replace comments that already exist |

Comments are written to `auto_comment` in the gradebook, so they appear in
formgrader and in the generated feedback HTML, and you can edit any of them by
hand before releasing.

Requires `nbgrader` to be importable. It is not a declared dependency, since
the in-notebook use of this package does not need it.

---

## Command line

```bash
bwgrader check                  # is a key present in this environment?
bwgrader check --live           # also send one real request
bwgrader review --solution solution.py --task task.json
bwgrader batch --assignment Blatt_3 --tasks blatt_3.json
```

`bwgrader check` is the quickest way to confirm the autograding container
has both the key and network access before you release an assignment.

The task file for `review` is JSON:

```json
{
  "prompt": "Schreiben Sie eine Funktion get_aminoacids(), ...",
  "focus": "Mengen (set) zur Entfernung von Redundanz",
  "criteria": ["Nutzt set()", "Kommt ohne explizite Schleife aus"]
}
```

---

## Package structure

```txt
bwgrader_feedback_tool/
│
├── pyproject.toml
├── README.md
├── .gitignore
├── .vscode/settings.json
│
├── bwgrader/
│   ├── __init__.py
│   ├── cli.py                              # sub-command dispatch
│   ├── argument_parser/
│   │   └── argument_parser.py
│   ├── anthropic_api/
│   │   └── api_connection.py               # key resolution, client factory
│   ├── models/
│   │   ├── task.py                         # exercise description
│   │   └── review_result.py                # feedback result
│   ├── review/
│   │   ├── review.py                       # review_function, review_source, run
│   │   └── review_parameters.py
│   ├── batch/
│   │   ├── batch.py                        # offline review of autograded submissions
│   │   └── batch_parameters.py
│   └── check/
│       ├── check.py
│       └── check_parameters.py
│
└── tests/
    └── test_review.py
```

---

## Local development

```bash
git clone https://github.com/YOUR-USERNAME/bwgrader_feedback_tool.git
cd bwgrader_feedback_tool
pip install -e .
pip install pytest
pytest
```

The suite runs without an API key and without network access.

---

## Note on repository visibility

If this repository is public, anyone can read the system prompt in
`bwgrader/review/review.py`. Keep per-exercise criteria in the notebook's
hidden test cells rather than in the package, so the package stays generic
and nothing exercise-specific is exposed.

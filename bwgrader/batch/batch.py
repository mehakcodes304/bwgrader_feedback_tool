"""Offline review of autograded submissions.

This subcommand exists so that the API key never has to be present in the
autograding container. nbgrader runs untrusted student code there, and any
secret in that environment can be read by a submission that simply prints
os.environ. Running the review afterwards, from the instructor's own
environment, removes that exposure entirely.

Workflow:

    nbgrader autograde Blatt_3          # assertions decide the points
    bwgrader batch --assignment Blatt_3 --tasks blatt_3.json
    nbgrader generate_feedback Blatt_3  # comments appear in the HTML
"""

import json

from logging import getLogger
from pathlib import Path

from bwgrader.batch.batch_parameters import BatchParameters
from bwgrader.models.task import Task
from bwgrader.review.review import review_source

logger = getLogger(__name__)


def load_tasks(task_file: Path) -> dict[str, Task]:
    """Loads task descriptions keyed by nbgrader solution cell id.

    The file is JSON of the form::

        {
          "L3_1": {
            "prompt": "Schreiben Sie eine Funktion ...",
            "focus": "Mengen (set)",
            "criteria": ["Nutzt set()", "Ohne Schleife"]
          }
        }

    Args:
        task_file (Path): Path to the JSON file.

    Returns:
        dict[str, Task]: Mapping of solution cell id to task description.
    """
    raw = json.loads(task_file.read_text(encoding="utf-8"))

    return {
        cell_id: Task(
            prompt=entry["prompt"],
            focus=entry.get("focus", ""),
            criteria=entry.get("criteria", []),
            kind=entry.get("kind", "code"),
            expected_points=entry.get("expected_points", []),
        )
        for cell_id, entry in raw.items()
    }


def read_solution_cells(notebook_path: Path) -> dict[str, str]:
    """Extracts the source of every nbgrader solution cell in a notebook.

    Args:
        notebook_path (Path): Path to an autograded .ipynb file.

    Returns:
        dict[str, str]: Mapping of grade_id to the student's cell source.
    """
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    sources: dict[str, str] = {}

    for cell in notebook.get("cells", []):
        metadata = cell.get("metadata", {}).get("nbgrader", {})

        if not metadata.get("solution"):
            continue

        grade_id = metadata.get("grade_id")

        if not grade_id:
            continue

        source = cell.get("source", "")

        if isinstance(source, list):
            source = "".join(source)

        sources[grade_id] = source

    return sources


def run(parameters: BatchParameters) -> None:
    """Reviews every submission for one assignment and stores the comments.

    Args:
        parameters (BatchParameters): Paths and settings for the run.
    """
    from nbgrader.api import Gradebook, MissingEntry

    tasks = load_tasks(parameters.task_file)
    logger.info(f"Loaded {len(tasks)} task description(s) from {parameters.task_file}.")

    reviewed = 0
    skipped = 0
    failed = 0

    with Gradebook(parameters.gradebook_url) as gradebook:
        students = (
            [parameters.student]
            if parameters.student
            else [student.id for student in gradebook.students]
        )

        for student_id in students:
            try:
                submission = gradebook.find_submission(parameters.assignment, student_id)
            except MissingEntry:
                logger.info(f"No submission for {student_id}, skipping.")
                continue

            for submitted_notebook in submission.notebooks:
                notebook_path = (
                    parameters.autograded_directory
                    / student_id
                    / parameters.assignment
                    / f"{submitted_notebook.name}.ipynb"
                )

                if not notebook_path.is_file():
                    logger.warning(f"Missing autograded notebook: {notebook_path}")
                    continue

                sources = read_solution_cells(notebook_path)

                for comment in submitted_notebook.comments:
                    cell_id = comment.name
                    task = tasks.get(cell_id)

                    if task is None:
                        continue

                    if comment.auto_comment and not parameters.overwrite:
                        logger.info(
                            f"{student_id}/{cell_id}: comment exists, skipping. "
                            "Pass --overwrite to replace it."
                        )
                        skipped += 1
                        continue

                    source = sources.get(cell_id, "").strip()

                    if not source:
                        logger.warning(f"{student_id}/{cell_id}: empty solution, skipping.")
                        skipped += 1
                        continue

                    result = review_source(
                        source,
                        task,
                        parameters.environment_variable,
                        parameters.model,
                    )

                    if not result.available:
                        logger.error(f"{student_id}/{cell_id}: {result.error}")
                        failed += 1
                        continue

                    if parameters.dry_run:
                        logger.info(f"{student_id}/{cell_id} (dry run):\n{result.text}\n")
                    else:
                        comment.auto_comment = result.text
                        gradebook.db.commit()
                        logger.info(f"{student_id}/{cell_id}: comment written.")

                    reviewed += 1

    logger.info(
        f"Done. {reviewed} reviewed, {skipped} skipped, {failed} failed."
        + (" No changes written (dry run)." if parameters.dry_run else "")
    )

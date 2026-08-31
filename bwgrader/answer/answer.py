"""Automatic grading of written answers submitted in code cells.

A markdown answer cell cannot be read from Python, so written tasks that
should be graded automatically are set up as code cells in which the
student writes prose behind comment markers:

    # ANTWORT:
    # Wird eine Liste mit einer ganzen Zahl multipliziert, so werden
    # die Elemente wiederholt aneinandergehängt.

The hidden test cell below it recovers that text from the kernel's input
history and turns it into a mark.

Two deliberate design choices:

- The model does not decide the mark. It reports which of the expected
  content points it can find; the threshold on the Task decides whether
  that is enough. The bar is instructor policy and is auditable.
- Failures award the mark rather than withholding it. If the API is
  unreachable the student keeps the point and the instructor reviews it,
  because a network fault must never cost somebody a grade.
"""

import re

from logging import getLogger

from bwgrader.anthropic_api.api_connection import (
    DEFAULT_ENVIRONMENT_VARIABLE,
    DEFAULT_MODEL,
)
from bwgrader.models.task import Task
from bwgrader.models.verdict import Verdict
from bwgrader.review.review import judge_source

logger = getLogger(__name__)

DEFAULT_MARKER = "# ANTWORT:"

EMPTY_MESSAGE = (
    "Es wurde keine Antwort abgegeben. Schreiben Sie Ihre Antwort als "
    "Kommentar unter die Zeile '# ANTWORT:'."
)


def collect_answer(marker: str = DEFAULT_MARKER) -> str:
    """Recovers the student's written answer from the kernel input history.

    Scans backwards through the cells executed so far, ignoring the cell
    this is called from, and returns the comment text that follows the
    marker line in the most recent cell that contains one.

    Args:
        marker (str): The line introducing the answer.

    Returns:
        str: The answer with comment markers removed, or an empty string
            if no marked cell was found.
    """
    try:
        from IPython import get_ipython

        shell = get_ipython()

        if shell is None:
            logger.warning("Not running under IPython; no answer to collect.")
            return ""

        history = shell.user_ns.get("_ih", [])
    except ImportError:
        logger.warning("IPython is not available; no answer to collect.")
        return ""

    # history[-1] is the cell currently executing, so start one earlier.
    for source in reversed(history[:-1]):
        if marker not in source:
            continue

        _, _, after = source.partition(marker)
        return strip_comment_markers(after)

    logger.warning(f"No cell containing {marker!r} found in the input history.")

    return ""


def strip_comment_markers(text: str) -> str:
    """Turns commented-out prose back into plain text.

    Args:
        text (str): Cell source following the marker line.

    Returns:
        str: The prose with leading '#' characters removed.
    """
    lines = []

    for line in text.splitlines():
        stripped = line.strip()

        if not stripped:
            continue

        if stripped.startswith("#"):
            lines.append(re.sub(r"^#+\s*", "", stripped))
        else:
            # A student who forgot the '#' would produce a SyntaxError
            # before reaching this point, but be forgiving anyway.
            lines.append(stripped)

    return "\n".join(lines).strip()


def grade_answer(
    task: Task,
    marker: str = DEFAULT_MARKER,
    environment_variable: str = DEFAULT_ENVIRONMENT_VARIABLE,
    model: str = DEFAULT_MODEL,
) -> Verdict:
    """Collects the written answer and grades it. Never raises.

    Call .assert_passed() on the result to turn the verdict into a mark.

    Args:
        task (Task): The exercise, including expected_points and the
            required_points threshold.
        marker (str): The line introducing the answer.
        environment_variable (str): Variable holding the Anthropic API key.
        model (str): Model identifier to use.

    Returns:
        Verdict: The decision and the feedback.
    """
    answer = collect_answer(marker)

    if not answer:
        logger.info("Empty answer; failing without contacting the API.")
        return Verdict(
            text=EMPTY_MESSAGE,
            passed=False,
            covered=[],
            required=task.threshold(),
            total=len(task.expected_points),
        )

    return judge_source(answer, task, environment_variable, model)

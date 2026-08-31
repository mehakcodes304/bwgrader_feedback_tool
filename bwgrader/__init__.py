"""Claude-assisted feedback and grading for nbgrader on BW Jupyter.

The names below are re-exported so that a hidden test cell needs only:

    from bwgrader import Task, grade_answer

The fully qualified paths remain available and are used internally.
"""

from bwgrader.anthropic_api.api_connection import AnthropicAPI, MissingAPIKeyError
from bwgrader.answer.answer import collect_answer, grade_answer
from bwgrader.models.review_result import ReviewResult
from bwgrader.models.task import Task
from bwgrader.models.verdict import Verdict
from bwgrader.review.review import judge_source, review_function, review_source

__version__ = "0.4.0"

__all__ = [
    "AnthropicAPI",
    "MissingAPIKeyError",
    "ReviewResult",
    "Task",
    "Verdict",
    "collect_answer",
    "grade_answer",
    "judge_source",
    "review_function",
    "review_source",
    "__version__",
]

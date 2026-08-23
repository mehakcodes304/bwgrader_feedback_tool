"""Claude-assisted written feedback for nbgrader assignments on BW Jupyter.

The names below are re-exported so that a hidden test cell needs only:

    from bwgrader import Task, review_function

The fully qualified paths remain available and are used internally:

    from bwgrader.review.review import review_function
"""

from bwgrader.anthropic_api.api_connection import AnthropicAPI, MissingAPIKeyError
from bwgrader.models.review_result import ReviewResult
from bwgrader.models.task import Task
from bwgrader.review.review import review_function, review_source

__version__ = "0.1.0"

__all__ = [
    "AnthropicAPI",
    "MissingAPIKeyError",
    "ReviewResult",
    "Task",
    "review_function",
    "review_source",
    "__version__",
]

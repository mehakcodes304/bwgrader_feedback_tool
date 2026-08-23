from dataclasses import dataclass
from pathlib import Path

from bwgrader.anthropic_api.api_connection import (
    DEFAULT_ENVIRONMENT_VARIABLE,
    DEFAULT_MODEL,
)


@dataclass
class ReviewParameters:
    solution_file: Path
    task_file: Path
    environment_variable: str
    model: str

    @classmethod
    def from_args(cls, args) -> "ReviewParameters":
        """Create a ReviewParameters instance from command line arguments.

        Args:
            args: Command line arguments parsed by argparse.

        Returns:
            ReviewParameters: An instance describing the review to perform.
        """
        return cls(
            solution_file=Path(args.solution),
            task_file=Path(args.task),
            environment_variable=args.environment_variable or DEFAULT_ENVIRONMENT_VARIABLE,
            model=args.model or DEFAULT_MODEL,
        )

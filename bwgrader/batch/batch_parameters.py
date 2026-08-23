from dataclasses import dataclass
from pathlib import Path

from bwgrader.anthropic_api.api_connection import (
    DEFAULT_ENVIRONMENT_VARIABLE,
    DEFAULT_MODEL,
)


@dataclass
class BatchParameters:
    course_directory: Path
    assignment: str
    task_file: Path
    student: str | None
    overwrite: bool
    dry_run: bool
    environment_variable: str
    model: str

    @property
    def gradebook_url(self) -> str:
        """The SQLAlchemy URL of the nbgrader gradebook.

        Returns:
            str: A sqlite URL pointing at gradebook.db in the course directory.
        """
        return f"sqlite:///{self.course_directory / 'gradebook.db'}"

    @property
    def autograded_directory(self) -> Path:
        """The directory holding autograded submissions.

        Returns:
            Path: <course_directory>/autograded
        """
        return self.course_directory / "autograded"

    @classmethod
    def from_args(cls, args) -> "BatchParameters":
        """Create a BatchParameters instance from command line arguments.

        Args:
            args: Command line arguments parsed by argparse.

        Returns:
            BatchParameters: An instance describing the batch run.
        """
        return cls(
            course_directory=Path(args.course_directory).expanduser().resolve(),
            assignment=args.assignment,
            task_file=Path(args.tasks).expanduser().resolve(),
            student=args.student,
            overwrite=args.overwrite,
            dry_run=args.dry_run,
            environment_variable=args.environment_variable or DEFAULT_ENVIRONMENT_VARIABLE,
            model=args.model or DEFAULT_MODEL,
        )

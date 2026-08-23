import argparse

from bwgrader.anthropic_api.api_connection import (
    DEFAULT_ENVIRONMENT_VARIABLE,
    DEFAULT_MODEL,
)


class ArgumentParser:
    @staticmethod
    def create_parser() -> argparse.ArgumentParser:
        """Builds the command line parser for the bwgrader tool.

        Returns:
            argparse.ArgumentParser: A parser with all sub-commands attached.
        """
        parser = argparse.ArgumentParser(
            prog="bwgrader",
            description=(
                "Claude-assisted written feedback for nbgrader assignments. "
                "The tool never awards points; nbgrader assertions do that."
            ),
        )

        subparsers = parser.add_subparsers(dest="command")

        ArgumentParser._add_check_parser(subparsers)
        ArgumentParser._add_review_parser(subparsers)
        ArgumentParser._add_batch_parser(subparsers)

        return parser

    @staticmethod
    def _add_batch_parser(subparsers) -> None:
        """Attaches the 'batch' sub-command.

        Args:
            subparsers: The sub-parser collection to attach to.
        """
        batch = subparsers.add_parser(
            "batch",
            help="Review autograded submissions and write comments to the gradebook.",
        )
        batch.add_argument(
            "--assignment",
            required=True,
            help="Assignment name as registered in nbgrader, e.g. Blatt_3.",
        )
        batch.add_argument(
            "--tasks",
            required=True,
            help="JSON file mapping solution cell ids to task descriptions.",
        )
        batch.add_argument(
            "--course-directory",
            dest="course_directory",
            default=".",
            help="nbgrader course directory holding gradebook.db (default: current).",
        )
        batch.add_argument(
            "--student",
            default=None,
            help="Review only this student. Useful for a first test run.",
        )
        batch.add_argument(
            "--overwrite",
            action="store_true",
            help="Replace comments that already exist.",
        )
        batch.add_argument(
            "--dry-run",
            dest="dry_run",
            action="store_true",
            help="Print the reviews without writing to the gradebook.",
        )
        batch.add_argument(
            "--environment-variable",
            dest="environment_variable",
            default=DEFAULT_ENVIRONMENT_VARIABLE,
            help=f"Variable holding the API key (default: {DEFAULT_ENVIRONMENT_VARIABLE}).",
        )
        batch.add_argument(
            "--model",
            default=DEFAULT_MODEL,
            help=f"Model identifier (default: {DEFAULT_MODEL}).",
        )

    @staticmethod
    def _add_check_parser(subparsers) -> None:
        """Attaches the 'check' sub-command.

        Args:
            subparsers: The sub-parser collection to attach to.
        """
        check = subparsers.add_parser(
            "check",
            help="Report whether this environment can generate reviews.",
        )
        check.add_argument(
            "--environment-variable",
            dest="environment_variable",
            default=DEFAULT_ENVIRONMENT_VARIABLE,
            help=f"Variable holding the API key (default: {DEFAULT_ENVIRONMENT_VARIABLE}).",
        )
        check.add_argument(
            "--model",
            default=DEFAULT_MODEL,
            help=f"Model identifier (default: {DEFAULT_MODEL}).",
        )
        check.add_argument(
            "--live",
            action="store_true",
            help="Send a real request to the API instead of only checking the key.",
        )

    @staticmethod
    def _add_review_parser(subparsers) -> None:
        """Attaches the 'review' sub-command.

        Args:
            subparsers: The sub-parser collection to attach to.
        """
        review = subparsers.add_parser(
            "review",
            help="Review a solution file against a task description.",
        )
        review.add_argument(
            "--solution",
            required=True,
            help="Path to a Python file containing the student's solution.",
        )
        review.add_argument(
            "--task",
            required=True,
            help="Path to a JSON file with keys 'prompt', 'focus' and 'criteria'.",
        )
        review.add_argument(
            "--environment-variable",
            dest="environment_variable",
            default=DEFAULT_ENVIRONMENT_VARIABLE,
            help=f"Variable holding the API key (default: {DEFAULT_ENVIRONMENT_VARIABLE}).",
        )
        review.add_argument(
            "--model",
            default=DEFAULT_MODEL,
            help=f"Model identifier (default: {DEFAULT_MODEL}).",
        )

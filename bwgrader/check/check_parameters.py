from dataclasses import dataclass

from bwgrader.anthropic_api.api_connection import (
    DEFAULT_ENVIRONMENT_VARIABLE,
    DEFAULT_MODEL,
)


@dataclass
class CheckParameters:
    environment_variable: str
    model: str
    live: bool

    @classmethod
    def from_args(cls, args) -> "CheckParameters":
        """Create a CheckParameters instance from command line arguments.

        Args:
            args: Command line arguments parsed by argparse.

        Returns:
            CheckParameters: An instance describing the check to perform.
        """
        return cls(
            environment_variable=args.environment_variable or DEFAULT_ENVIRONMENT_VARIABLE,
            model=args.model or DEFAULT_MODEL,
            live=args.live,
        )

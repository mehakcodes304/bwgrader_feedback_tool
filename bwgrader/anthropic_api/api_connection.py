import os

from anthropic import Anthropic
from logging import getLogger

logger = getLogger(__name__)

DEFAULT_ENVIRONMENT_VARIABLE = "auto_grading_key"
DEFAULT_MODEL = "claude-sonnet-5"


class MissingAPIKeyError(RuntimeError):
    """Raised when no usable API key is present in the environment."""


class AnthropicAPI:
    @staticmethod
    def read_key_from_environment(
        environment_variable: str = DEFAULT_ENVIRONMENT_VARIABLE,
    ) -> str:
        """Reads the Anthropic API key from the process environment.

        The key is never accepted as a function argument. This prevents it
        from being written into a notebook cell, where nbgrader would carry
        it into the generated feedback HTML.

        Args:
            environment_variable (str): Name of the variable holding the key.

        Returns:
            str: The API key.

        Raises:
            MissingAPIKeyError: If the variable is unset or malformed.
        """
        key = os.environ.get(environment_variable, "").strip()

        if not key:
            logger.warning(
                f"Environment variable '{environment_variable}' is not set in this process."
            )
            raise MissingAPIKeyError(
                f"Environment variable '{environment_variable}' is not set. "
                "For the 'batch' workflow, set it in your own shell before "
                "running bwgrader. If you instead call the API from inside a "
                "test cell, BW Jupyter injects it into the autograding "
                "container only, and it is absent from interactive kernels."
            )

        if not key.startswith("sk-"):
            logger.warning(
                f"Environment variable '{environment_variable}' does not look like an API key."
            )
            raise MissingAPIKeyError(
                f"Environment variable '{environment_variable}' does not start "
                "with 'sk-' and is therefore not a valid Anthropic API key."
            )

        return key

    @staticmethod
    def create_from_environment(
        environment_variable: str = DEFAULT_ENVIRONMENT_VARIABLE,
    ) -> Anthropic:
        """Creates an Anthropic client using the key from the environment.

        Args:
            environment_variable (str): Name of the variable holding the key.

        Returns:
            Anthropic: A configured client.

        Raises:
            MissingAPIKeyError: If no usable key is available.
        """
        api_key = AnthropicAPI.read_key_from_environment(environment_variable)
        logger.info("Anthropic client created from environment.")

        return Anthropic(api_key=api_key)

    @staticmethod
    def key_is_available(
        environment_variable: str = DEFAULT_ENVIRONMENT_VARIABLE,
    ) -> bool:
        """Reports whether a usable key is present. Never raises.

        Args:
            environment_variable (str): Name of the variable holding the key.

        Returns:
            bool: True if a well-formed key is present.
        """
        try:
            AnthropicAPI.read_key_from_environment(environment_variable)
            return True
        except MissingAPIKeyError:
            return False

from logging import getLogger

from bwgrader.anthropic_api.api_connection import AnthropicAPI, MissingAPIKeyError
from bwgrader.check.check_parameters import CheckParameters

logger = getLogger(__name__)


def run(parameters: CheckParameters) -> None:
    """Reports whether this environment can generate reviews.

    Intended to be run inside the autograding container, where the API key
    is present, as well as in an interactive kernel, where it is not.

    Args:
        parameters (CheckParameters): Settings for the check.
    """
    variable = parameters.environment_variable

    if not AnthropicAPI.key_is_available(variable):
        logger.warning(f"No usable key found in '{variable}'.")
        logger.info(
            "This is expected in an interactive kernel. On BW Jupyter the key "
            "is injected into the autograding container only."
        )
        return

    logger.info(f"A well-formed key is present in '{variable}'.")

    if not parameters.live:
        logger.info("Skipping the live request. Pass --live to contact the API.")
        return

    try:
        client = AnthropicAPI.create_from_environment(variable)
        message = client.messages.create(
            model=parameters.model,
            max_tokens=16,
            messages=[{"role": "user", "content": "Antworte mit dem Wort OK."}],
        )
        reply = "".join(
            block.text for block in message.content if block.type == "text"
        ).strip()
        logger.info(f"Live request to {parameters.model} succeeded. Reply: {reply}")
    except MissingAPIKeyError as error:
        logger.error(f"Key became unavailable: {error}")
    except Exception as error:  # noqa: BLE001
        logger.error(f"Live request failed: {type(error).__name__}: {error}")

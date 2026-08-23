import inspect
import json
import textwrap

from logging import getLogger
from typing import Callable

from bwgrader.anthropic_api.api_connection import (
    DEFAULT_ENVIRONMENT_VARIABLE,
    DEFAULT_MODEL,
    AnthropicAPI,
    MissingAPIKeyError,
)
from bwgrader.models.review_result import ReviewResult
from bwgrader.models.task import Task
from bwgrader.review.review_parameters import ReviewParameters

logger = getLogger(__name__)

MAX_TOKENS = 350

CODE_SYSTEM_PROMPT = textwrap.dedent(
    """
    Du bist Korrekturassistenz für ein Bioinformatik-Praktikum an einer
    deutschen Universität und bewertest kurze Python-Lösungen von
    Studierenden.

    Regeln:
    - Die inhaltliche Korrektheit wurde bereits durch automatische Tests
      geprüft. Kommentiere NICHT, ob das Ergebnis richtig ist.
    - Beurteile ausschliesslich Stil, Eleganz und ob der didaktische
      Kernpunkt der Aufgabe verstanden wurde.
    - Der umgebende Notebook-Kontext (Variablen wie codon_table sowie
      Importe) ist vorhanden. Melde KEINE NameError oder fehlenden
      Definitionen für Namen, die offensichtlich aus dem Notebook stammen.
    - Vergib KEINE Punkte und nenne keine Punktzahl.
    - Antworte auf Deutsch, freundlich und konkret, in höchstens vier Sätzen.
    - Beginne mit einem Satz zum Gelungenen, dann höchstens ein konkreter
      Verbesserungsvorschlag.
    """
).strip()

PROSE_SYSTEM_PROMPT = textwrap.dedent(
    """
    Du bist Korrekturassistenz für ein Bioinformatik-Praktikum an einer
    deutschen Universität und bewertest schriftliche Antworten von
    Studierenden.

    Regeln:
    - Anders als bei Programmieraufgaben gibt es hier KEINE automatischen
      Tests. Beurteile daher auch, ob die Antwort fachlich zutrifft.
    - Prüfe, ob die genannten Inhaltspunkte abgedeckt sind, und benenne
      konkret, was fehlt oder fachlich ungenau ist.
    - Vergib KEINE Punkte und nenne keine Punktzahl; die Bewertung nimmt
      die Lehrperson vor.
    - Bewerte den Inhalt, nicht Rechtschreibung oder Formatierung.
    - Eine kurze, aber vollständige Antwort ist nicht schlechter als eine
      lange. Verlange keine zusätzliche Länge um ihrer selbst willen.
    - Ist die Antwort leer oder ohne inhaltlichen Bezug zur Aufgabe, sage
      das sachlich und knapp.
    - Antworte auf Deutsch, freundlich und konkret, in höchstens vier Sätzen.
    - Beginne mit einem Satz zum Gelungenen, dann die wichtigste Lücke.
    """
).strip()

UNAVAILABLE_MESSAGE = (
    "Automatische Rückmeldung ist in dieser Umgebung nicht verfügbar. "
    "Die Punktevergabe ist davon nicht betroffen."
)

FAILED_MESSAGE = (
    "Die automatische Rückmeldung konnte nicht erzeugt werden. "
    "Die Punktevergabe ist davon nicht betroffen."
)


def review_source(
    source: str,
    task: Task,
    environment_variable: str = DEFAULT_ENVIRONMENT_VARIABLE,
    model: str = DEFAULT_MODEL,
) -> ReviewResult:
    """Reviews a snippet of student source code. Never raises.

    Args:
        source (str): The student's code as text.
        task (Task): Description of the exercise being solved.
        environment_variable (str): Variable holding the Anthropic API key.
        model (str): Model identifier to use for the review.

    Returns:
        ReviewResult: The feedback, or a notice if it could not be produced.
    """
    try:
        client = AnthropicAPI.create_from_environment(environment_variable)
    except MissingAPIKeyError as error:
        logger.warning(f"Review skipped: {error}")
        return ReviewResult(text=UNAVAILABLE_MESSAGE, available=False, error=str(error))
    except ImportError as error:
        logger.warning(f"Review skipped, anthropic not importable: {error}")
        return ReviewResult(text=UNAVAILABLE_MESSAGE, available=False, error=str(error))

    if task.kind == "prose":
        system_prompt = PROSE_SYSTEM_PROMPT
        answer_block = f"EINGEREICHTE ANTWORT:\n{source.strip()}"
    else:
        system_prompt = CODE_SYSTEM_PROMPT
        answer_block = f"EINGEREICHTE LÖSUNG:\n```python\n{source.strip()}\n```"

    user_prompt = f"{task.render()}\n\n{answer_block}\n\nGib deine Rückmeldung."

    try:
        message = client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        text = "".join(
            block.text for block in message.content if block.type == "text"
        ).strip()

        if not text:
            raise ValueError("The model returned an empty response.")

        logger.info("Review generated successfully.")

        return ReviewResult(text=text)
    except Exception as error:  # noqa: BLE001 - must never reach the test cell
        logger.error(f"Review failed: {type(error).__name__}: {error}")
        return ReviewResult(
            text=FAILED_MESSAGE,
            available=False,
            error=f"{type(error).__name__}: {error}",
        )


def review_function(
    function: Callable,
    task: Task,
    environment_variable: str = DEFAULT_ENVIRONMENT_VARIABLE,
    model: str = DEFAULT_MODEL,
) -> ReviewResult:
    """Reviews a function defined by the student. Never raises.

    This is the entry point intended for nbgrader hidden test cells.

    Args:
        function (Callable): The student's function object.
        task (Task): Description of the exercise being solved.
        environment_variable (str): Variable holding the Anthropic API key.
        model (str): Model identifier to use for the review.

    Returns:
        ReviewResult: The feedback, or a notice if it could not be produced.
    """
    try:
        source = inspect.getsource(function)
    except (OSError, TypeError) as error:
        logger.warning(f"Could not read source of {function!r}: {error}")
        return ReviewResult(
            text="Der Quelltext der Funktion konnte nicht gelesen werden.",
            available=False,
            error=str(error),
        )

    return review_source(source, task, environment_variable, model)


def run(parameters: ReviewParameters) -> None:
    """Reviews a solution file from the command line.

    The task file is JSON with the keys 'prompt', 'focus' and 'criteria'.

    Args:
        parameters (ReviewParameters): Paths and settings for the review.
    """
    source = parameters.solution_file.read_text(encoding="utf-8")
    task_data = json.loads(parameters.task_file.read_text(encoding="utf-8"))

    task = Task(
        prompt=task_data["prompt"],
        focus=task_data.get("focus", ""),
        criteria=task_data.get("criteria", []),
    )

    result = review_source(
        source,
        task,
        parameters.environment_variable,
        parameters.model,
    )
    result.show()

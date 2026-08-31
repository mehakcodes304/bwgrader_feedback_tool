import inspect
import json
import re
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
from bwgrader.models.verdict import Verdict
from bwgrader.models.task import Task
from bwgrader.review.review_parameters import ReviewParameters

logger = getLogger(__name__)

MAX_TOKENS = 350

JUDGE_SYSTEM_PROMPT = textwrap.dedent(
    """
    Du bist Korrekturassistenz für ein Bioinformatik-Praktikum an einer
    deutschen Universität und prüfst schriftliche Antworten von
    Studierenden.

    Deine Aufgabe hat zwei Teile.

    Erstens: Prüfe für jeden nummerierten Inhaltspunkt, ob die Antwort ihn
    inhaltlich abdeckt. Es zählt der Sinn, nicht die Formulierung; eine
    andere Wortwahl oder ein passendes Beispiel genügt. Ein Punkt gilt
    nur dann als abgedeckt, wenn die Antwort ihn tatsächlich ausdrückt -
    nicht, wenn er bloss nicht widerlegt wird. Enthält die Antwort einen
    fachlichen Fehler, gilt der betroffene Punkt als nicht abgedeckt.

    Zweitens: Formuliere eine kurze Rückmeldung auf Deutsch.

    Regeln für die Rückmeldung:
    - Höchstens vier Sätze, freundlich und konkret.
    - Beginne mit einem Satz zum Gelungenen, dann die wichtigste Lücke.
    - Nenne KEINE Punktzahl und kein Ergebnis wie "bestanden".
    - Bewerte den Inhalt, nicht Rechtschreibung oder Formatierung.
    - Eine kurze, aber vollständige Antwort ist nicht schlechter als eine
      lange. Verlange keine zusätzliche Länge um ihrer selbst willen.

    Antworte in genau diesem Format, ohne weiteren Text:
    ABGEDECKT: <Komma-getrennte Nummern, oder KEINE>
    RUECKMELDUNG: <dein Text>
    """
).strip()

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


JUDGE_UNAVAILABLE_MESSAGE = (
    "Die automatische Bewertung war nicht möglich. Die Aufgabe wurde "
    "vorläufig als bestanden gewertet und wird von der Lehrperson geprüft."
)


def parse_covered(response: str, total: int) -> list[int]:
    """Extracts the covered point indices from the model's reply.

    Args:
        response (str): The raw reply.
        total (int): How many expected points the task defines.

    Returns:
        list[int]: Sorted, de-duplicated indices within 1..total.

    Raises:
        ValueError: If no ABGEDECKT line is present.
    """
    for line in response.splitlines():
        stripped = line.strip()

        if not stripped.upper().startswith("ABGEDECKT:"):
            continue

        _, _, values = stripped.partition(":")

        if values.strip().upper() in {"KEINE", "NONE", "-", ""}:
            return []

        found = set()

        for token in re.findall(r"\d+", values):
            index = int(token)

            if 1 <= index <= total:
                found.add(index)

        return sorted(found)

    raise ValueError("The reply contained no ABGEDECKT line.")


def parse_feedback(response: str) -> str:
    """Extracts the feedback text from the model's reply.

    Args:
        response (str): The raw reply.

    Returns:
        str: The feedback, or the whole reply if the label is missing.
    """
    lines = response.splitlines()

    for index, line in enumerate(lines):
        stripped = line.strip()

        if stripped.upper().startswith(("RUECKMELDUNG:", "RÜCKMELDUNG:")):
            _, _, first = stripped.partition(":")
            rest = "\n".join(lines[index + 1:]).strip()

            return (first.strip() + ("\n" + rest if rest else "")).strip()

    return response.strip()


def judge_source(
    answer: str,
    task: Task,
    environment_variable: str = DEFAULT_ENVIRONMENT_VARIABLE,
    model: str = DEFAULT_MODEL,
) -> Verdict:
    """Decides whether a written answer covers enough content points.

    The model reports coverage; the threshold on the task decides the
    outcome. Any failure awards the mark rather than withholding it.

    Args:
        answer (str): The student's written answer as plain text.
        task (Task): The exercise, including expected_points.
        environment_variable (str): Variable holding the Anthropic API key.
        model (str): Model identifier to use.

    Returns:
        Verdict: The decision and the feedback. Never raises.
    """
    required = task.threshold()
    total = len(task.expected_points)

    if not total:
        logger.warning("Task defines no expected_points; passing by default.")
        return Verdict(
            text="Für diese Aufgabe sind keine Inhaltspunkte hinterlegt.",
            passed=True,
            required=0,
            total=0,
            available=False,
        )

    try:
        client = AnthropicAPI.create_from_environment(environment_variable)
    except (MissingAPIKeyError, ImportError) as error:
        logger.warning(f"Judging skipped: {error}")
        return Verdict(
            text=JUDGE_UNAVAILABLE_MESSAGE,
            passed=True,
            required=required,
            total=total,
            available=False,
            error=str(error),
        )

    user_prompt = (
        f"{task.render()}\n\n"
        f"EINGEREICHTE ANTWORT:\n{answer.strip()}\n\n"
        "Prüfe die Inhaltspunkte und gib deine Rückmeldung."
    )

    try:
        message = client.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            system=JUDGE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
        )
        response = "".join(
            block.text for block in message.content if block.type == "text"
        ).strip()

        covered = parse_covered(response, total)
        feedback = parse_feedback(response)

        passed = len(covered) >= required

        logger.info(
            f"Judged: {len(covered)}/{total} covered, "
            f"required {required}, passed={passed}"
        )

        return Verdict(
            text=feedback,
            passed=passed,
            covered=covered,
            required=required,
            total=total,
        )
    except Exception as error:  # noqa: BLE001 - must never reach the test cell
        logger.error(f"Judging failed: {type(error).__name__}: {error}")
        return Verdict(
            text=JUDGE_UNAVAILABLE_MESSAGE,
            passed=True,
            required=required,
            total=total,
            available=False,
            error=f"{type(error).__name__}: {error}",
        )

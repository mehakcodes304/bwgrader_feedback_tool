import json

from pathlib import Path

from bwgrader.anthropic_api.api_connection import AnthropicAPI, MissingAPIKeyError
from bwgrader.argument_parser.argument_parser import ArgumentParser
from bwgrader.check.check_parameters import CheckParameters
from bwgrader.models.task import Task
from bwgrader.review.review import review_function, review_source, run
from bwgrader.review.review_parameters import ReviewParameters

TASK = Task(
    prompt="Schreiben Sie eine Funktion, die eine Menge zurückgibt.",
    focus="Verwendung von set()",
    criteria=["Nutzt set()", "Keine unnötige Schleife"],
)


def sample_solution():
    return set([1, 2, 3])


class TestApiConnection:
    def test_key_missing_raises(self, monkeypatch):
        monkeypatch.delenv("auto_grading_key", raising=False)

        try:
            AnthropicAPI.read_key_from_environment()
        except MissingAPIKeyError:
            return

        raise AssertionError("Expected MissingAPIKeyError")

    def test_malformed_key_raises(self, monkeypatch):
        monkeypatch.setenv("auto_grading_key", "definitely-not-a-key")

        try:
            AnthropicAPI.read_key_from_environment()
        except MissingAPIKeyError:
            return

        raise AssertionError("Expected MissingAPIKeyError")

    def test_key_is_available_never_raises(self, monkeypatch):
        monkeypatch.delenv("auto_grading_key", raising=False)
        assert AnthropicAPI.key_is_available() is False

        monkeypatch.setenv("auto_grading_key", "sk-ant-fake-value-for-testing")
        assert AnthropicAPI.key_is_available() is True


class TestReviewNeverRaises:
    """The property that protects student marks."""

    def test_missing_key_returns_notice(self, monkeypatch):
        monkeypatch.delenv("auto_grading_key", raising=False)

        result = review_function(sample_solution, TASK)

        assert result.available is False
        assert "nicht verfügbar" in result.text
        assert result.error

    def test_malformed_key_returns_notice(self, monkeypatch):
        monkeypatch.setenv("auto_grading_key", "not-a-key")

        result = review_source("def f(): pass", TASK)

        assert result.available is False

    def test_unreadable_source_returns_notice(self, monkeypatch):
        monkeypatch.delenv("auto_grading_key", raising=False)

        # Built-ins have no retrievable source.
        result = review_function(len, TASK)

        assert result.available is False


class TestTask:
    def test_render_includes_all_sections(self):
        rendered = TASK.render()

        assert "AUFGABENSTELLUNG" in rendered
        assert "DIDAKTISCHER KERNPUNKT" in rendered
        assert "- Nutzt set()" in rendered

    def test_render_omits_empty_sections(self):
        rendered = Task(prompt="Nur die Aufgabe.").render()

        assert "DIDAKTISCHER KERNPUNKT" not in rendered
        assert "STILKRITERIEN" not in rendered


class TestArgumentParser:
    def test_check_command_parses(self):
        args = ArgumentParser.create_parser().parse_args(["check", "--live"])

        parameters = CheckParameters.from_args(args)

        assert args.command == "check"
        assert parameters.live is True
        assert parameters.environment_variable == "auto_grading_key"

    def test_review_command_parses(self):
        args = ArgumentParser.create_parser().parse_args(
            ["review", "--solution", "s.py", "--task", "t.json"]
        )

        parameters = ReviewParameters.from_args(args)

        assert args.command == "review"
        assert parameters.solution_file == Path("s.py")
        assert parameters.task_file == Path("t.json")

    def test_no_command_is_allowed(self):
        args = ArgumentParser.create_parser().parse_args([])

        assert args.command is None


class TestCliRun:
    def test_review_run_reads_files(self, tmp_path, monkeypatch, capsys):
        monkeypatch.delenv("auto_grading_key", raising=False)

        solution = tmp_path / "solution.py"
        solution.write_text("def f():\n    return set()\n", encoding="utf-8")

        task = tmp_path / "task.json"
        task.write_text(
            json.dumps({"prompt": "Eine Menge zurückgeben.", "criteria": ["set()"]}),
            encoding="utf-8",
        )

        run(
            ReviewParameters(
                solution_file=solution,
                task_file=task,
                environment_variable="auto_grading_key",
                model="claude-sonnet-5",
            )
        )

        assert "Rückmeldung" in capsys.readouterr().out


class TestPackageExports:
    def test_short_imports_available(self):
        import bwgrader

        assert bwgrader.__version__ == "0.1.0"
        assert bwgrader.Task is Task
        assert bwgrader.review_function is review_function

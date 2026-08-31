from dataclasses import dataclass, field
from typing import Literal

Kind = Literal["code", "prose"]


@dataclass
class Task:
    """Describes one exercise so the reviewer can judge it in context."""

    prompt: str
    """The exercise text exactly as the students received it."""

    focus: str = ""
    """The didactic point being tested, e.g. 'Mengen (set)'."""

    criteria: list[str] = field(default_factory=list)
    """Short statements describing good style for this exercise."""

    kind: Kind = "code"
    """'code' for a programming task, 'prose' for a written answer.

    Written answers have no assertions behind them, so the review is the
    only automated feedback the student receives and it must also address
    whether the content is right. Code tasks are checked by assertions
    first, so the review deliberately stays off the topic of correctness.
    """

    expected_points: list[str] = field(default_factory=list)
    """For prose tasks: the content points a full answer should mention."""

    required_points: int | None = None
    """How many expected_points must be covered to earn the mark.

    None means all of them. Set this deliberately: it is the threshold
    the grade depends on, and it is instructor policy rather than
    something the model decides.
    """

    def threshold(self) -> int:
        """The number of content points required to pass.

        Returns:
            int: required_points, or the total count when it is None.
        """
        if self.required_points is None:
            return len(self.expected_points)

        return max(0, min(self.required_points, len(self.expected_points)))

    def render(self) -> str:
        """Renders the task as the prompt section sent to the model.

        Returns:
            str: A formatted description of the exercise.
        """
        sections = [f"AUFGABENSTELLUNG:\n{self.prompt.strip()}"]

        if self.focus:
            sections.append(f"DIDAKTISCHER KERNPUNKT:\n{self.focus.strip()}")

        if self.expected_points:
            bullets = "\n".join(
                f"{index}. {point}"
                for index, point in enumerate(self.expected_points, start=1)
            )
            sections.append(f"ERWARTETE INHALTSPUNKTE:\n{bullets}")

        if self.criteria:
            label = "BEWERTUNGSKRITERIEN" if self.kind == "prose" else "STILKRITERIEN"
            bullets = "\n".join(f"- {criterion}" for criterion in self.criteria)
            sections.append(f"{label}:\n{bullets}")

        return "\n\n".join(sections)

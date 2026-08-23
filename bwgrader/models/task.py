from dataclasses import dataclass, field


@dataclass
class Task:
    """Describes one exercise so the reviewer can judge it in context."""

    prompt: str
    """The exercise text exactly as the students received it."""

    focus: str = ""
    """The didactic point being tested, e.g. 'Mengen (set)'."""

    criteria: list[str] = field(default_factory=list)
    """Short statements describing good style for this exercise."""

    def render(self) -> str:
        """Renders the task as the prompt section sent to the model.

        Returns:
            str: A formatted description of the exercise.
        """
        sections = [f"AUFGABENSTELLUNG:\n{self.prompt.strip()}"]

        if self.focus:
            sections.append(f"DIDAKTISCHER KERNPUNKT:\n{self.focus.strip()}")

        if self.criteria:
            bullets = "\n".join(f"- {criterion}" for criterion in self.criteria)
            sections.append(f"STILKRITERIEN:\n{bullets}")

        return "\n\n".join(sections)

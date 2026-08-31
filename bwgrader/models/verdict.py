from dataclasses import dataclass, field


@dataclass
class Verdict:
    """The outcome of an automatically graded written answer.

    The decision is made here, not by the model. The model reports which
    of the expected content points it can find; this class compares that
    count against the threshold the instructor set on the Task.
    """

    text: str
    """The feedback shown to the student."""

    passed: bool = True
    """Whether the answer clears the threshold."""

    covered: list[int] = field(default_factory=list)
    """1-based indices of the expected content points found in the answer."""

    required: int = 0
    """How many points had to be covered."""

    total: int = 0
    """How many expected content points the task defines."""

    available: bool = True
    """False when the review could not be generated."""

    error: str | None = None
    """Diagnostic detail for the instructor. Not shown by show()."""

    def __str__(self) -> str:
        return self.text

    def show(self, heading: str = "Rückmeldung") -> None:
        """Prints the feedback in a form that reads well in feedback HTML.

        Args:
            heading (str): Heading placed above the feedback text.
        """
        print()
        print(heading)
        print("-" * len(heading))
        print(self.text)

        if self.available and self.total:
            print()
            print(f"Abgedeckte Inhaltspunkte: {len(self.covered)} von {self.total} "
                  f"(erforderlich: {self.required})")

    def assert_passed(self, heading: str = "Rückmeldung") -> None:
        """Prints the feedback, then raises if the answer did not pass.

        In nbgrader an autograded cell awards its points when it runs
        cleanly and none when it raises, so this is what turns the verdict
        into a mark.

        Args:
            heading (str): Heading placed above the feedback text.

        Raises:
            AssertionError: If the answer did not clear the threshold. The
                feedback text is used as the message so that it appears in
                the generated feedback HTML.
        """
        self.show(heading)

        if not self.passed:
            raise AssertionError(self.text)

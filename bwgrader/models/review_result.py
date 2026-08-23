from dataclasses import dataclass


@dataclass
class ReviewResult:
    """The outcome of a feedback request.

    A result is always returned, including on failure, so that a test cell
    containing a review call never raises and never costs a student points.
    """

    text: str
    """The feedback shown to the student."""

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

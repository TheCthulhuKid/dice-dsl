class ScriptedPrompt:
    """Answers each question with the next of the given answers, whatever the question is."""

    def __init__(self, *answers: str) -> None:
        self._answers = iter(answers)

    def __call__(self, question: str) -> str:
        return next(self._answers)


class ScriptedRng:
    """Hands out the given dice in order and records each range it was asked for."""

    def __init__(self, *values: int) -> None:
        self._values = iter(values)
        self.asked: list[tuple[int, int]] = []

    def randint(self, a: int, b: int) -> int:
        self.asked.append((a, b))
        return next(self._values)

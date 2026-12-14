class ScriptedRng:
    """Hands out the given dice in order and records each range it was asked for."""

    def __init__(self, *values: int) -> None:
        self._values = iter(values)
        self.asked: list[tuple[int, int]] = []

    def randint(self, a: int, b: int) -> int:
        self.asked.append((a, b))
        return next(self._values)

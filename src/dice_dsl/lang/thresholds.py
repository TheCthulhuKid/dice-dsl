from typing import Literal

type Outcome = Literal["fail", "partial", "success"]


def outcome_for(total: int, partial_from: int, success_from: int) -> Outcome:
    """Name the total: a fail below `partial_from`, a success from `success_from`, a partial between."""
    if total < partial_from:
        return "fail"
    if total < success_from:
        return "partial"
    return "success"

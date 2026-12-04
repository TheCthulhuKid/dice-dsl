from typing import Literal

type Outcome = Literal["fail", "partial", "success"]


def outcome_for(total: int, partial_from: int, success_from: int) -> Outcome:
    if total < partial_from:
        return "fail"
    if total < success_from:
        return "partial"
    return "success"

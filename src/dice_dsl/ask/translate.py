from collections.abc import Callable, Sequence

lazy import torch

from dice_dsl.ask.chars import END_ID, SEPARATOR, UnknownCharacterError, decode, encode
from dice_dsl.lang.ast import Expr
from dice_dsl.lang.parser import parse
from dice_dsl.lang.tokens import DiceSyntaxError
lazy from dice_dsl.ask.model import DiceModel

MAX_ANSWER_LENGTH: int = 32
MAX_REQUEST_LENGTH: int = 95

type Translate = Callable[[str], Expr]


class TranslationError(Exception): ...


type NextId = Callable[[Sequence[int]], int]


def complete(request: str, next_id: NextId) -> str:
    """Return the answer text, without the end mark. Raise TranslationError if it never ends."""
    start = encode(request + SEPARATOR)
    answer = []

    while len(answer) <= MAX_ANSWER_LENGTH:
        picked = next_id(start + answer)
        if picked == END_ID:
            return decode(answer)
        answer.append(picked)
    raise TranslationError(f"The answer did not end within {MAX_ANSWER_LENGTH} characters")


def translate(request: str, next_id: NextId) -> Expr:
    """Return the tree of the model's answer. Raise TranslationError if there is no usable answer."""
    if len(request) > MAX_REQUEST_LENGTH:
        raise TranslationError(f"A request can be at most {MAX_REQUEST_LENGTH} long")
    try:
        text = complete(request, next_id)
        return parse(text)
    except (DiceSyntaxError, UnknownCharacterError) as error:
        raise TranslationError(str(error)) from error


def greedy(model: DiceModel) -> NextId:
    """Return a NextId that asks the model and takes the most likely character."""
    device = next(model.parameters()).device

    def next_id(ids: Sequence[int]) -> int:
        tensor = torch.tensor([list(ids)], device=device)
        with torch.no_grad():
            scores = model(tensor)
        last = scores[0, -1]
        return last.argmax().item()

    return next_id

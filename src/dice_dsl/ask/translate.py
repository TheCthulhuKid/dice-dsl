from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

lazy import torch

from dice_dsl.ask.chars import END_ID, SEPARATOR, UnknownCharacterError, decode, encode
from dice_dsl.corpus.describe import MAX_SENTENCE_LENGTH
from dice_dsl.lang.ast import Expr
from dice_dsl.lang.parser import parse
from dice_dsl.lang.tokens import DiceSyntaxError
lazy from dice_dsl.ask.model import DiceModel
lazy from dice_dsl.ask.train import load_model, pick_device

MAX_ANSWER_LENGTH: int = 32
# One cap for both: a request longer than any sentence the model was trained on is refused.
MAX_REQUEST_LENGTH: int = MAX_SENTENCE_LENGTH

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


def load_translate(model_path: Path) -> Translate:
    """Return a Translate that asks the model saved at `model_path`, taking its most likely answer.

    A `~` in the path is expanded. The model goes on the GPU when one is found, and the device is
    named on standard error.
    """
    model = load_model(model_path.expanduser(), pick_device())
    return partial(translate, next_id=greedy(model))

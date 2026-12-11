import pytest
import torch
from torch import Tensor, nn

from dice_dsl.ask.chars import CHARS, encode
from dice_dsl.ask.model import ModelConfig
from dice_dsl.ask.translate import (
    MAX_ANSWER_LENGTH,
    MAX_REQUEST_LENGTH,
    NextId,
    TranslationError,
    complete,
    greedy,
    translate,
)
from dice_dsl.lang.parser import MAX_DICE, parse


def scripted(answer: str) -> NextId:
    """A fake model that gives `answer` one character per call, whatever it is shown."""
    ids = iter(encode(answer))
    return lambda so_far: next(ids)


class NextInTheTable(nn.Module):
    """A fake network: at every position, the likeliest character is the one after the input's."""

    def __init__(self) -> None:
        super().__init__()
        self.weight = nn.Parameter(torch.zeros(1))

    def forward(self, ids: Tensor) -> Tensor:
        return nn.functional.one_hot(ids + 1, len(CHARS)).float()


def test_complete_gives_the_answer_without_the_end_mark():
    assert complete("roll four d6 and drop the lowest", scripted("4d6dl1\n")) == "4d6dl1"


def test_an_answer_that_never_ends_raises():
    # Twice the cap and no end mark: a loop without a cap runs the fake dry instead of hanging.
    with pytest.raises(TranslationError):
        complete("roll four d6", scripted("1" * MAX_ANSWER_LENGTH * 2))


def test_an_answer_as_long_as_the_cap_gets_through():
    longest = "1" * MAX_ANSWER_LENGTH

    assert complete("roll four d6", scripted(longest + "\n")) == longest


def test_good_text_gives_its_tree():
    assert translate("Roll four d6 and drop the lowest", scripted("4d6dl1\n")) == parse("4d6dl1")


def test_text_that_does_not_parse_raises():
    with pytest.raises(TranslationError):
        translate("roll four d6", scripted("4d\n"))


def test_an_answer_over_the_ceiling_raises():
    with pytest.raises(TranslationError):
        translate("roll a mountain of d6", scripted(f"{MAX_DICE + 1}d6\n"))


def test_a_request_too_long_for_the_model_raises():
    with pytest.raises(TranslationError):
        translate("d" * (MAX_REQUEST_LENGTH + 1), scripted("1d6\n"))


def test_a_character_outside_the_table_raises():
    assert "🎲" not in CHARS
    with pytest.raises(TranslationError):
        translate("roll 2d6 🎲", scripted("2d6\n"))


def test_the_caps_fit_the_real_model():
    separator = 1
    assert MAX_REQUEST_LENGTH + separator + MAX_ANSWER_LENGTH <= ModelConfig().context


def test_greedy_takes_the_likeliest_character_at_the_last_position():
    assert greedy(NextInTheTable())([3, 9, 5]) == 6

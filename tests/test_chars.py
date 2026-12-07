import random

import pytest

from dice_dsl.ask.chars import END, SEPARATOR, UnknownCharacterError, decode, encode, encode_pair
from dice_dsl.corpus.dataset import make_pairs


def test_text_survives_the_round_trip():
    assert decode(encode("roll 4d6, drop the lowest and add 2")) == "roll 4d6, drop the lowest and add 2"


def test_capitals_are_encoded_as_lower_case():
    assert encode("Roll 2D20") == encode("roll 2d20")


def test_pair_becomes_request_separator_answer_end():
    assert decode(encode_pair("a d6", "1d6")) == "a d6" + SEPARATOR + "1d6" + END


def test_unknown_character_raises():
    with pytest.raises(UnknownCharacterError):
        encode("roll 4d6 🎲")


def test_every_generated_pair_can_be_encoded():
    for pair in make_pairs(random.Random(1), 500):
        encode_pair(pair.text, pair.notation)

import random
import re

import pytest

from dice_dsl.corpus.describe import UnsupportedRollError, describe, number_word
from dice_dsl.corpus.generate import random_roll
from dice_dsl.lang.ast import BinaryOp, Dice, Expr, Number, Select

# 5d8dl2 - 3: uses every version 1 feature and has no special name such as "advantage".
ROLL = BinaryOp("-", Dice(5, 8, select=Select("dl", 2)), Number(3))
ROLL_NUMBERS = {"5": "five", "8": "eight", "2": "two", "3": "three"}


def sentences(roll: Expr, seed: int) -> list[str]:
    rng = random.Random(seed)
    return [describe(roll, rng) for _ in range(200)]


def test_number_words_are_right():
    assert number_word(1) == "one"
    assert number_word(13) == "thirteen"
    assert number_word(20) == "twenty"
    assert number_word(21) == "twenty-one"
    assert number_word(100) == "one hundred"


def test_same_seed_gives_the_same_sentence():
    assert sentences(ROLL, seed=1) == sentences(ROLL, seed=1)
    assert sentences(ROLL, seed=1) != sentences(ROLL, seed=2)


def test_a_roll_outside_version_one_raises():
    rng = random.Random(1)
    with pytest.raises(UnsupportedRollError):
        describe(Dice(3, 6, explode=True), rng)
    with pytest.raises(UnsupportedRollError):
        describe(BinaryOp("+", Dice(1, 20), Dice(1, 6)), rng)


def test_one_roll_is_said_in_several_ways():
    assert len(set(sentences(ROLL, seed=3))) >= 3


def test_every_sentence_names_every_number_in_the_roll():
    for sentence in sentences(ROLL, seed=4):
        said = re.findall(r"[a-z]+|\d+", sentence.lower())
        for digits, word in ROLL_NUMBERS.items():
            assert digits in said or word in said, f"{digits} is missing from: {sentence}"


def test_every_generated_roll_can_be_described():
    rng = random.Random(5)
    for _ in range(500):
        roll = random_roll(rng)
        assert describe(roll, rng).strip(), roll


def test_no_sentence_means_two_different_rolls():
    rng = random.Random(6)
    meaning: dict[str, Expr] = {}
    for _ in range(5000):
        roll = random_roll(rng)
        sentence = describe(roll, rng)
        assert meaning.setdefault(sentence, roll) == roll, sentence


def test_an_eight_sided_die_is_not_called_a_eight_sided():
    for sentence in sentences(Dice(1, 8), seed=7):
        assert "a eight" not in sentence.lower() and "a 8" not in sentence.lower(), sentence


def test_every_number_is_said_both_as_a_digit_and_as_a_word():
    said = {
        token for sentence in sentences(ROLL, seed=8) for token in re.findall(r"[a-z]+|\d+", sentence.lower())
    }
    for digits, word in ROLL_NUMBERS.items():
        assert digits in said and word in said, f"{digits} / {word}"

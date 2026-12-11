import random
import re

import pytest

from dice_dsl.ask.translate import MAX_REQUEST_LENGTH
from dice_dsl.corpus.describe import UnsupportedRollError, _with_typo, describe, number_word
from dice_dsl.corpus.generate import random_roll
from dice_dsl.lang.ast import BinaryOp, Dice, Expr, Number, Select

# 5d8dl2 - 3: uses every version 1 feature and has no special name such as "advantage".
ROLL = BinaryOp("-", Dice(5, 8, select=Select("dl", 2)), Number(3))
ROLL_NUMBERS = {"5": "five", "8": "eight", "2": "two", "3": "three"}


def sentences(roll: Expr, seed: int) -> list[str]:
    rng = random.Random(seed)
    return [describe(roll, rng) for _ in range(200)]


def words(roll: Expr, seed: int) -> set[str]:
    """Return every whole word said of a roll, so "disadvantage" does not count as "advantage"."""
    return {word for sentence in sentences(roll, seed) for word in re.findall(r"[a-z]+", sentence.lower())}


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
    # The advantage wording is chosen at random, so one seed could raise by luck.
    for seed in range(20):
        with pytest.raises(UnsupportedRollError):
            describe(Dice(2, 20, explode=True, select=Select("kh", 1)), random.Random(seed))
    with pytest.raises(UnsupportedRollError):
        describe(BinaryOp("+", Dice(1, 20), Dice(1, 6)), rng)


def test_one_roll_is_said_in_several_ways():
    assert len(set(sentences(ROLL, seed=3))) >= 3


def test_every_sentence_names_every_number_in_the_roll():
    for sentence in sentences(ROLL, seed=4):
        said = re.findall(r"[a-z]+|\d+", sentence.lower())
        for digits, word in ROLL_NUMBERS.items():
            assert digits in said or word in said, f"{digits} is missing from: {sentence}"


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


def test_an_advantage_roll_is_sometimes_called_advantage():
    assert "advantage" in words(Dice(2, 20, select=Select("kh", 1)), seed=9)
    assert "disadvantage" in words(Dice(4, 12, select=Select("kl", 3)), seed=9)


def test_a_roll_without_the_advantage_shape_is_never_called_advantage():
    keeps_too_few = Dice(4, 6, select=Select("kh", 1))

    assert not {"advantage", "disadvantage"} & (words(ROLL, seed=10) | words(keeps_too_few, seed=10))


def test_a_typo_never_changes_a_number():
    sentence = "roll 4d100 drop the lowest 2 and add 13"
    misspelt = [_with_typo(sentence, random.Random(seed)) for seed in range(200)]

    assert any(text != sentence for text in misspelt)
    for text in misspelt:
        assert re.findall(r"\d+", text) == ["4", "100", "2", "13"], text


def test_every_sentence_fits_the_request_cap():
    rng = random.Random(11)
    for _ in range(5000):
        sentence = describe(random_roll(rng), rng)
        assert len(sentence) <= MAX_REQUEST_LENGTH, sentence

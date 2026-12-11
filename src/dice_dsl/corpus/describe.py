import random
from collections.abc import Callable

from dice_dsl.corpus.phrases import (
    ADVANTAGE_PHRASES,
    BASE_NUMBERS,
    BASE_TENS,
    COMPACT_CHANCE,
    COMPACT_DICE_PHRASES,
    COMPACT_SELECTOR_PHRASES,
    DICE_PHRASES,
    DIGIT_CHANCE,
    FILLER_CHANCE,
    GAME_TERM_CHANCE,
    LEAD_INS,
    MODIFIER_PHRASES,
    NUMBER_WORDS,
    PERCENTILE_DICE_PHRASE,
    SELECTOR_PHRASES,
    SINGULAR_DICE_PHRASES,
    SINGULAR_SELECTOR_PHRASES,
    TRAILERS,
    TYPO_CHANCE,
)
from dice_dsl.lang.ast import BinaryOp, Dice, Expr, Number, Select

MAX_SENTENCE_LENGTH: int = 95


class UnsupportedRollError(ValueError): ...


def number_word(number: int) -> str:
    """Return the English word for a given number between 0 and 100.

    Raises `ValueError` if the number is outside the range.
    """
    if number < 0 or number > 100:
        raise ValueError("Numbers must be between 0 and 100")
    if number < 20:
        return BASE_NUMBERS[number]
    if number in BASE_TENS:
        return BASE_TENS[number]
    ones = number % 10
    tens = number - ones
    return f"{BASE_TENS[tens]}-{BASE_NUMBERS[ones]}"


def describe(roll: Expr, rng: random.Random) -> str:
    """Return an English representation, form chosen randomly, from a dice term with an optional modifier.

    Raises `UnsupportedRollError` if the expression isn't supported.
    """
    match roll:
        case Dice():
            return _finished(_dice_phrase(roll, rng), rng)
        case BinaryOp("+" | "-" as op, Dice() as dice, Number() as number):
            return _finished(f"{_dice_phrase(dice, rng)} {_modifier_phrase(op, number, rng)}", rng)
        case _:
            raise UnsupportedRollError("only one dice term with an optional modifier is supported")


def _dice_phrase(dice: Dice, rng: random.Random) -> str:
    if dice.explode:
        raise UnsupportedRollError("Explode is not yet supported")
    if _has_advantage_shape(dice) and rng.random() < GAME_TERM_CHANCE:
        return _game_term_phrase(dice, rng)
    roll = _dice_words(dice, rng)
    if dice.select is not None:
        roll = f"{roll} {_select_phrase(dice.select, rng)}"
    return roll


def _dice_words(dice: Dice, rng: random.Random) -> str:
    # The compact form is notation, so it only reads right with digits: "4d6", never "fourdsix".
    if rng.random() < COMPACT_CHANCE:
        return rng.choice(COMPACT_DICE_PHRASES).format(count=dice.count, sides=dice.sides)
    template = rng.choice(_fitting_phrases(dice))
    sides = _word_or_digit(dice.sides, rng)
    count = _word_or_digit(dice.count, rng)
    return template.format(article=_article(sides), count=count, sides=sides)


def _fitting_phrases(dice: Dice) -> tuple[str, ...]:
    if dice.count == 1 and dice.sides == 100:
        return PERCENTILE_DICE_PHRASE + SINGULAR_DICE_PHRASES
    if dice.count == 1:
        return SINGULAR_DICE_PHRASES
    return DICE_PHRASES


def _article(sides: str) -> str:
    """Return "an" when the sides, as a word or as digits, start with a vowel sound, and "a" otherwise."""
    starts_with_vowel_sound = sides.startswith(("e", "8")) or sides in ("11", "18")
    return "an" if starts_with_vowel_sound else "a"


def _select_phrase(select: Select, rng: random.Random) -> str:
    if rng.random() < COMPACT_CHANCE:
        return rng.choice(COMPACT_SELECTOR_PHRASES).format(kind=select.kind, count=select.count)
    terms = SINGULAR_SELECTOR_PHRASES if select.count == 1 else SELECTOR_PHRASES
    template = rng.choice(terms[select.kind])
    return template.format(count=_word_or_digit(select.count, rng))


def _modifier_phrase(op: str, number: Number, rng: random.Random) -> str:
    template = rng.choice(MODIFIER_PHRASES[op])
    return template.format(number=_word_or_digit(number.value, rng))


def _word_or_digit(number: int, rng: random.Random) -> str:
    if rng.random() < DIGIT_CHANCE:
        return str(number)
    return number_word(number)


def _with_filler(sentence: str, rng: random.Random) -> str:
    result = sentence
    if rng.random() < FILLER_CHANCE:
        result = f"{rng.choice(LEAD_INS)} {result}"
    if rng.random() < FILLER_CHANCE:
        result = f"{result}{rng.choice(TRAILERS)}"
    if len(result) > MAX_SENTENCE_LENGTH:
        return sentence
    return result


def _has_advantage_shape(dice: Dice) -> bool:
    if dice.select is None or dice.select.kind not in ADVANTAGE_PHRASES:
        return False
    return dice.count - 1 == dice.select.count


def _game_term_phrase(dice: Dice, rng: random.Random) -> str:
    smaller = Dice(count=dice.count - 1, sides=dice.sides)
    words = _dice_words(smaller, rng)
    phrase = rng.choice(ADVANTAGE_PHRASES[dice.select.kind])
    return phrase.format(dice_words=words)


def _with_typo(sentence: str, rng: random.Random) -> str:
    words = sentence.split()
    idxs = [
        idx
        for idx, word in enumerate(words)
        if word.isalpha() and len(word) >= 4 and word not in NUMBER_WORDS
    ]
    if not idxs:
        return sentence
    idx = rng.choice(idxs)
    typo_func = rng.choice(_TYPOS)
    words[idx] = typo_func(words[idx], rng)
    return " ".join(words)


def _drop_a_letter(word: str, rng: random.Random) -> str:
    idx = rng.randrange(len(word))
    return word[:idx] + word[idx + 1 :]


def _swap_neighbours(word: str, rng: random.Random) -> str:
    idx = rng.randrange(len(word) - 1)
    return word[:idx] + word[idx + 1] + word[idx] + word[idx + 2 :]


_TYPOS: tuple[Callable[[str, random.Random], str], ...] = (_drop_a_letter, _swap_neighbours)


def _finished(sentence: str, rng: random.Random) -> str:
    sentence = _with_filler(sentence, rng)
    if rng.random() < TYPO_CHANCE:
        sentence = _with_typo(sentence, rng)
    return sentence

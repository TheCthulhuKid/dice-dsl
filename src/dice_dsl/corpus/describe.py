import random

from dice_dsl.lang.ast import BinaryOp, Dice, Expr, Number, Select

BASE_NUMBERS: tuple[str, ...] = (
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
)
BASE_TENS: dict[int, str] = {
    20: "twenty",
    30: "thirty",
    40: "forty",
    50: "fifty",
    60: "sixty",
    70: "seventy",
    80: "eighty",
    90: "ninety",
}
COMPACT_CHANCE: float = 0.4
DIGIT_CHANCE: float = 0.3
SELECTOR_PHRASES: dict[str, tuple[str, ...]] = {
    "dh": ("drop the highest {count} dice", "throw the highest {count} results away"),
    "dl": ("drop the lowest {count} dice", "throw the lowest {count} results away"),
    "kh": ("keep the highest {count} dice", "keep the highest {count} results"),
    "kl": ("keep the lowest {count} dice", "keep the lowest {count} results"),
}
SINGULAR_SELECTOR_PHRASES: dict[str, tuple[str, ...]] = {
    "dh": ("drop the highest", "throw the highest away"),
    "dl": ("drop the lowest", "throw the lowest away"),
    "kh": ("keep the highest die", "keep the highest"),
    "kl": ("keep the lowest die", "keep the lowest"),
}
DICE_PHRASES: tuple[str, ...] = (
    "{count} {sides} sided dice",
    "Roll {count} d {sides}",
    "D {sides}, {count} of 'em",
)
SINGULAR_DICE_PHRASES: tuple[str, ...] = (
    "Roll a d {sides}",
    "A d {sides}",
    "Roll one {sides}-sided die",
    "Roll {article} {sides}-sided die",
)
MODIFIER_PHRASES: dict[str, tuple[str, ...]] = {
    "+": ("add {number}", "and add {number}", "plus {number}", "+ {number}"),
    "-": ("minus {number}", "take {number} away", "subtract {number}"),
}
PERCENTILE_DICE_PHRASE: tuple[str, ...] = ("Roll percentile dice",)
COMPACT_DICE_PHRASES: tuple[str, ...] = ("Roll {count}d{sides}", "{count}d{sides}")


class UnsupportedRollError(ValueError): ...


def number_word(number: int) -> str:
    """Return the English word for a given number between 0 and 100.

    Raises `ValueError` if the number is outside the range.
    """
    if number < 0 or number > 100:
        raise ValueError("Numbers must be between 0 and 100")
    if number == 100:
        return "one hundred"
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
            return _dice_phrase(roll, rng)
        case BinaryOp("+" | "-" as op, Dice() as dice, Number() as number):
            return f"{_dice_phrase(dice, rng)} {_modifier_phrase(op, number, rng)}"
        case _:
            raise UnsupportedRollError("only one dice term with an optional modifier is supported")


def _dice_phrase(dice: Dice, rng: random.Random) -> str:
    if dice.explode:
        raise UnsupportedRollError("Explode is not yet supported")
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

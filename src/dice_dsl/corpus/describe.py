import random
from collections.abc import Callable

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
    100: "one hundred",
}
NUMBER_WORDS: tuple[str, ...] = (*BASE_NUMBERS, *BASE_TENS.values(), "hundred")
COMPACT_CHANCE: float = 0.4
DIGIT_CHANCE: float = 0.3
SELECTOR_PHRASES: dict[str, tuple[str, ...]] = {
    "dh": (
        "drop the highest {count} dice",
        "throw the highest {count} results away",
        "drop the {count} best",
        "lose the highest {count}",
        "discard the highest {count}",
        "drop highest {count}",
    ),
    "dl": (
        "drop the lowest {count} dice",
        "throw the lowest {count} results away",
        "drop the {count} worst",
        "lose the lowest {count}",
        "discard the lowest {count}",
        "drop lowest {count}",
    ),
    "kh": (
        "keep the highest {count} dice",
        "keep the highest {count} results",
        "keep the best {count}",
        "keep the {count} best",
        "keep highest {count}",
    ),
    "kl": (
        "keep the lowest {count} dice",
        "keep the lowest {count} results",
        "keep the worst {count}",
        "keep the {count} worst",
        "keep lowest {count}",
    ),
}
SINGULAR_SELECTOR_PHRASES: dict[str, tuple[str, ...]] = {
    "dh": (
        "drop the highest",
        "throw the highest away",
        "drop the best die",
        "lose the highest",
        "drop highest {count}",
    ),
    "dl": (
        "drop the lowest",
        "throw the lowest away",
        "drop the worst die",
        "lose the lowest",
        "drop lowest {count}",
    ),
    "kh": (
        "keep the highest die",
        "keep the highest",
        "keep the best die",
        "keep only the best",
        "keep highest {count}",
    ),
    "kl": (
        "keep the lowest die",
        "keep the lowest",
        "keep the worst die",
        "keep only the worst",
        "keep lowest {count}",
    ),
}
DICE_PHRASES: tuple[str, ...] = (
    "{count} {sides} sided dice",
    "Roll {count} d {sides}",
    "D {sides}, {count} of 'em",
    "Throw {count} {sides} sided dice",
    "Toss {count} d {sides}",
)
SINGULAR_DICE_PHRASES: tuple[str, ...] = (
    "Roll a d {sides}",
    "A d {sides}",
    "Roll one {sides}-sided die",
    "Roll {article} {sides}-sided die",
    "Throw a d {sides}",
    "Toss {article} {sides}-sided die",
)
MODIFIER_PHRASES: dict[str, tuple[str, ...]] = {
    "+": (
        "add {number}",
        "and add {number}",
        "plus {number}",
        "+ {number}",
        "with a bonus of {number}",
        "bonus of {number}",
    ),
    "-": (
        "minus {number}",
        "take {number} away",
        "subtract {number}",
        "- {number}",
        "less {number}",
        "penalty of {number}",
    ),
}
PERCENTILE_DICE_PHRASE: tuple[str, ...] = (
    "Roll percentile dice",
    "Percentile dice",
    "Roll the percentile dice",
    "A percentile roll",
)
COMPACT_DICE_PHRASES: tuple[str, ...] = ("Roll {count}d{sides}", "{count}d{sides}")
LEAD_INS: tuple[str, ...] = (
    "Please",
    "Okay,",
    "Now",
    "Quick,",
    "Hey,",
    "Please give me",
    "Can I get",
    "Could you give me",
    "I need",
    "I'd like",
    "We need",
    "Let's see",
    "For this check,",
    "For the attack,",
    "For damage,",
    "Time to find out.",
    "You feel it coming.",
    "The door creaks open.",
    "Something moves in the dark.",
)
# A trailer brings its own space or punctuation, so "?" and ", please" both sit right after the roll.
TRAILERS: tuple[str, ...] = (
    " please",
    ", please",
    " please!",
    " please?",
    "!",
    "?",
    ", thanks",
    " for me",
    " now",
    ", quickly",
    " for the check",
    " for initiative",
    " when you're ready",
    ". Good luck!",
    ". No pressure.",
)
FILLER_CHANCE: float = 0.4
ADVANTAGE_PHRASES: dict[str, tuple[str, ...]] = {
    "kh": ("{dice_words} with advantage", "{dice_words}, with advantage", "advantage on {dice_words}"),
    "kl": (
        "{dice_words} with disadvantage",
        "{dice_words}, with disadvantage",
        "disadvantage on {dice_words}",
    ),
}
GAME_TERM_CHANCE: float = 0.5
COMPACT_SELECTOR_PHRASES: tuple[str, ...] = ("{kind}{count}", "{kind} {count}")
TYPO_CHANCE: float = 0.15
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

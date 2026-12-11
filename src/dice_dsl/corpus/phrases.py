"""The wordings `describe` chooses from, and how often it takes each kind."""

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

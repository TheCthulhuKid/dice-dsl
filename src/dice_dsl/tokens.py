from dataclasses import dataclass
from enum import Enum


class DiceSyntaxError(Exception):
    message: str
    pos: int

    def __init__(self, message: str, pos: int) -> None:
        super().__init__(message)
        self.pos = pos
        self.message = message


class TokenKind(Enum):
    NUMBER = 0
    DICE = 1
    KEEP_HIGH = 2
    KEEP_LOW = 3
    DROP_HIGH = 4
    DROP_LOW = 5
    EXPLODE = 6
    PLUS = 7
    MINUS = 8
    STAR = 9
    LPAREN = 10
    RPAREN = 11


#  The order is important. Longest to shortest so that `dl` isn't missed due to `d`
FIXED_TOKENS: dict[str, TokenKind] = {
    "kh": TokenKind.KEEP_HIGH,
    "kl": TokenKind.KEEP_LOW,
    "dh": TokenKind.DROP_HIGH,
    "dl": TokenKind.DROP_LOW,
    "d": TokenKind.DICE,
    "!": TokenKind.EXPLODE,
    "+": TokenKind.PLUS,
    "-": TokenKind.MINUS,
    "*": TokenKind.STAR,
    "(": TokenKind.LPAREN,
    ")": TokenKind.RPAREN,
}

DIGITS = "0123456789"


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    text: str
    pos: int


def tokenize(source: str) -> list[Token]:
    """Return the tokenized source into its constituent parts skipping whitespace and keeping case.

    Raises a `DiceSyntaxError` if a token isn't recognised.
    """
    tokens: list[Token] = []
    index = 0
    lower = source.lower()
    while index < len(source):
        ch = source[index]
        if ch.isspace():
            index += 1
            continue
        if ch in DIGITS:
            start = index
            while index < len(source) and source[index] in DIGITS:
                index += 1
            tokens.append(Token(kind=TokenKind.NUMBER, text=source[start:index], pos=start))
            continue
        for word, kind in FIXED_TOKENS.items():
            if lower.startswith(word, index):
                tokens.append(Token(kind=kind, text=source[index : index + len(word)], pos=index))
                index += len(word)
                break
        else:
            raise DiceSyntaxError(f"Unknown character: {ch}", index)

    return tokens

from collections.abc import Sequence

CHARS: str = "abcdefghijklmnopqrstuvwxyz0123456789' ,+-.\t\n?!"
SEPARATOR: str = "\t"
END: str = "\n"
SEPARATOR_ID: int = CHARS.index(SEPARATOR)
END_ID: int = CHARS.index(END)


class UnknownCharacterError(ValueError): ...


def encode(text: str) -> list[int]:
    """Return a text encoded as a list based on each character's position in the `CHARS` table.

    Raises UnknownCharacterError if a character is not found in the table.
    """
    encoded = []
    for char in text.lower():
        try:
            encoded.append(CHARS.index(char))
        except ValueError as error:
            raise UnknownCharacterError(f"Unknown character '{char}' in text: {text}") from error
    return encoded


def decode(ids: Sequence[int]) -> str:
    """Return a string decoded from the `CHARS` table using the ids as indices."""
    return "".join(CHARS[index] for index in ids)


def encode_pair(text: str, notation: str) -> list[int]:
    """Return text and notation encoded separated by `SEPARATOR` and ending with `END`."""
    return encode(text + SEPARATOR) + encode(notation + END)

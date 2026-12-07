"""Checks a string against `grammar.gbnf` by reading the grammar itself, with no model runtime.

Covers the part of the GBNF format a small grammar uses: quoted text, character sets, rule names,
groups, `|`, and the repeats `*`, `+`, `?` and `{m,n}`. Anything else raises `ValueError`.
"""

import functools
import re
from dataclasses import dataclass
from importlib import resources

ESCAPES = {"n": "\n", "t": "\t", "r": "\r"}
REPEATS: dict[str, tuple[int, int | None]] = {"*": (0, None), "+": (1, None), "?": (0, 1)}
NAME = re.compile(r"[a-z][a-z0-9-]*")
RULE_START = re.compile(r"([a-z][a-z0-9-]*)[ \t]*::=")
COUNTED = re.compile(r"\{(\d+)(,(\d*))?\}")


@dataclass(frozen=True)
class Text:
    value: str


@dataclass(frozen=True)
class CharSet:
    ranges: tuple[tuple[str, str], ...]
    negated: bool


@dataclass(frozen=True)
class Rule:
    name: str


@dataclass(frozen=True)
class Sequence:
    items: tuple[Node, ...]


@dataclass(frozen=True)
class Choice:
    options: tuple[Node, ...]


@dataclass(frozen=True)
class Repeat:
    item: Node
    least: int
    most: int | None


type Node = Text | CharSet | Rule | Sequence | Choice | Repeat


def grammar_accepts(text: str) -> bool:
    """Return whether the whole of `text` is one string the grammar allows."""
    rules = _rules(resources.files("dice_dsl.lang").joinpath("grammar.gbnf").read_text())
    return len(text) in _ends(Rule("root"), text, 0, rules)


@functools.cache
def _rules(grammar: str) -> dict[str, Node]:
    reader = _Reader(grammar)
    rules = dict(iter(reader.rule, None))
    missing = (reader.used | {"root"}) - rules.keys()
    if missing:
        raise ValueError(f"grammar.gbnf has no rule called: {', '.join(sorted(missing))}")
    return rules


class _Reader:
    def __init__(self, grammar: str) -> None:
        self._text = grammar
        self._pos = 0
        self.used: set[str] = set()

    def error(self, message: str) -> ValueError:
        line = self._text.count("\n", 0, self._pos) + 1
        return ValueError(f"grammar.gbnf line {line}: {message}")

    def skip(self, newlines: bool) -> None:
        """Step over spaces and comments, and over line ends too when the rule carries on."""
        blank = " \t\r\n" if newlines else " \t\r"
        while self.peek() and self.peek() in blank + "#":
            if self.peek() == "#":
                while self.peek() not in ("\n", ""):
                    self._pos += 1
            else:
                self._pos += 1

    def peek(self) -> str:
        """Return the next character, or an empty string at the end of the grammar."""
        return self._text[self._pos : self._pos + 1]

    def take(self, pattern: re.Pattern[str]) -> re.Match[str] | None:
        match = pattern.match(self._text, self._pos)
        if match:
            self._pos = match.end()
        return match

    def accept(self, text: str) -> bool:
        if self._text.startswith(text, self._pos):
            self._pos += len(text)
            return True
        return False

    def rule(self) -> tuple[str, Node] | None:
        self.skip(newlines=True)
        if not self.peek():
            return None
        start = self.take(RULE_START)
        if not start:
            raise self.error("expected a rule, as in `name ::= ...`")
        body = self.choice(nested=False)
        if self.peek() and not self.accept("\n"):
            raise self.error(f"unexpected {self.peek()!r}")
        return start.group(1), body

    def choice(self, nested: bool) -> Node:
        options = [self.sequence(nested)]
        while self.accept("|"):
            # A line end straight after `|` carries the rule on, even outside brackets.
            self.skip(newlines=True)
            options.append(self.sequence(nested))
        return Choice(tuple(options))

    def sequence(self, nested: bool) -> Node:
        items = []
        self.skip(nested)
        while self.peek() and self.peek() not in "|)\n":
            items.append(self.repeated(self.item()))
            self.skip(nested)
        return Sequence(tuple(items))

    def item(self) -> Node:
        if self.accept('"'):
            return Text("".join(iter(lambda: self.character(closing='"'), None)))
        if self.accept("["):
            return self.char_set()
        if self.accept("("):
            inside = self.choice(nested=True)
            if not self.accept(")"):
                raise self.error("expected a closing ')'")
            return inside
        name = self.take(NAME)
        if not name:
            raise self.error(f"this checker does not understand {self.peek()!r} here")
        self.used.add(name.group())
        return Rule(name.group())

    def repeated(self, item: Node) -> Node:
        counted = self.take(COUNTED)
        if counted:
            least, comma, most = counted.groups()
            # `{2}` is exactly two, `{2,}` is two or more, `{2,5}` is two to five.
            if not comma:
                most = least
            return Repeat(item, int(least), int(most) if most else None)
        for symbol, (least, most) in REPEATS.items():
            if self.accept(symbol):
                return Repeat(item, least, most)
        return item

    def character(self, closing: str) -> str | None:
        """Read one character with its escape resolved, or return None at the closing mark."""
        if self.accept(closing):
            return None
        if self.peek() in ("\n", ""):
            raise self.error(f"expected a closing {closing!r}")
        escaped = self.accept("\\")
        char = self.peek()
        self._pos += 1
        return ESCAPES.get(char, char) if escaped else char

    def char_set(self) -> CharSet:
        negated = self.accept("^")
        ranges = []
        while (low := self.character(closing="]")) is not None:
            high = low
            if self.peek() == "-" and not self._text.startswith("-]", self._pos):
                self._pos += 1
                high = self.character(closing="]") or "-"
            ranges.append((low, high))
        return CharSet(tuple(ranges), negated)


def _ends(node: Node, text: str, start: int, rules: dict[str, Node]) -> set[int]:
    """Return every position where a match of `node` beginning at `start` can stop."""
    match node:
        case Text(value):
            return {start + len(value)} if text.startswith(value, start) else set()
        case CharSet(ranges, negated):
            if start == len(text):
                return set()
            inside = any(low <= text[start] <= high for low, high in ranges)
            return {start + 1} if inside != negated else set()
        case Rule(name):
            return _ends(rules[name], text, start, rules)
        case Choice(options):
            return {end for option in options for end in _ends(option, text, start, rules)}
        case Sequence(items):
            reached = {start}
            for item in items:
                reached = {end for pos in reached for end in _ends(item, text, pos, rules)}
            return reached
        case Repeat(item, least, most):
            return _repeat_ends(item, least, most, text, start, rules)
    raise TypeError(f"not a grammar node: {node!r}")


def _repeat_ends(
    item: Node, least: int, most: int | None, text: str, start: int, rules: dict[str, Node]
) -> set[int]:
    reached = {start}
    ends = {start} if least == 0 else set()
    count = 0
    while reached and (most is None or count < most):
        reached = {end for pos in reached for end in _ends(item, text, pos, rules)}
        count += 1
        if count >= least:
            # Dropping positions already found is what stops an item that can match nothing.
            reached -= ends
            ends |= reached
    return ends

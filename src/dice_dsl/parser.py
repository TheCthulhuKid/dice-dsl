from dice_dsl.ast import BinaryOp, Dice, Expr, Negate, Number, Select
from dice_dsl.tokens import DiceSyntaxError, Token, TokenKind, tokenize

SELECTORS = [TokenKind.DROP_HIGH, TokenKind.DROP_LOW, TokenKind.KEEP_HIGH, TokenKind.KEEP_LOW]


class _Parser:
    def __init__(self, source: str) -> None:
        self._index = 0
        self._tokens = tokenize(source)
        self._end = len(source)

    def error(self, message: str, token: Token | None = None) -> DiceSyntaxError:
        current = token or self.peek()
        return DiceSyntaxError(message, current.pos if current is not None else self._end)

    def peek(self) -> Token | None:
        if self._index < len(self._tokens):
            return self._tokens[self._index]
        return None

    def advance(self) -> Token:
        token = self._tokens[self._index]
        self._index += 1
        return token

    def at(self, *kinds: TokenKind) -> bool:
        token = self.peek()
        return token is not None and token.kind in kinds

    def accept(self, kind: TokenKind) -> bool:
        if self.at(kind):
            self.advance()
            return True
        return False

    def expr(self) -> Expr:
        left = self.term()
        while self.at(TokenKind.MINUS, TokenKind.PLUS):
            op = self.advance()
            right = self.term()
            left = BinaryOp(op.text, left, right)
        return left

    def term(self) -> Expr:
        left = self.unary()
        while self.at(TokenKind.STAR):
            op = self.advance()
            right = self.unary()
            left = BinaryOp(op.text, left, right)
        return left

    def unary(self) -> Expr:
        if self.at(TokenKind.MINUS):
            self.advance()
            return Negate(self.unary())
        return self.primary()

    def group(self) -> Expr:
        self.advance()
        inside = self.expr()
        if not self.at(TokenKind.RPAREN):
            raise self.error("Expected a closing ')'")
        self.advance()
        return inside

    def dice(self, count_token: Token) -> Dice:
        count = self.at_least(count_token)
        self.advance()
        if not self.at(TokenKind.NUMBER):
            raise self.error("Expected a number after 'd'")
        sides = self.at_least(self.advance(), minimum=2)
        explode = self.accept(TokenKind.EXPLODE)
        select = self.selector(count)
        return Dice(count=count, sides=sides, explode=explode, select=select)

    def selector(self, dice_count: int) -> Select | None:
        if not self.at(*SELECTORS):
            return None
        select_token = self.advance()
        if not self.at(TokenKind.NUMBER):
            raise self.error("Expected a number following a selector")
        count_token = self.advance()
        count = self.at_least(count_token)
        if count > dice_count:
            raise self.error(
                "The number of kept or dropped dice must be more than the number of dice rolled",
                count_token,
            )
        return Select(kind=select_token.text.lower(), count=count)

    def at_least(self, token: Token, minimum: int = 1) -> int:
        num = int(token.text)
        if num < minimum:
            raise self.error(f"Dice numbers must be at least {minimum}", token)
        return num

    def primary(self) -> Expr:
        if self.at(TokenKind.NUMBER):
            num = self.advance()
            if self.at(TokenKind.DICE):
                return self.dice(num)
            return Number(int(num.text))

        if self.at(TokenKind.LPAREN):
            return self.group()
        raise self.error("Expected a number or '('")


def parse(source: str) -> Expr:
    """Return the expression tree for `source`, with `*` binding tighter than `+` and `-`.

    Raises a `DiceSyntaxError` at the position of the first token that does not fit, or at
    `len(source)` when the input ends too early.
    """
    parser = _Parser(source=source)
    tree = parser.expr()
    extra = parser.peek()
    if extra is not None:
        raise parser.error(f"Unexpected '{extra.text}' token found")
    return tree

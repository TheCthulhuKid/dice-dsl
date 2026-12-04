from dice_dsl.ast import BinaryOp, Dice, Expr, Negate, Number
from dice_dsl.tokens import DiceSyntaxError, Token, TokenKind, tokenize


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
        count = self.positive(count_token)
        self.advance()
        if not self.at(TokenKind.NUMBER):
            raise self.error("Expected a number after 'd'")
        sides = self.positive(self.advance())
        return Dice(count, sides)

    def positive(self, token: Token) -> int:
        num = int(token.text)
        if num == 0:
            raise self.error("Dice numbers must be at least 1", token)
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

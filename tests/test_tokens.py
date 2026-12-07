import pytest

from dice_dsl.lang.tokens import DiceSyntaxError, Token, TokenKind, tokenize


def kinds(source: str) -> list[TokenKind]:
    return [token.kind for token in tokenize(source)]


def test_plain_expression_becomes_tokens_in_order():
    assert tokenize("2d6+3") == [
        Token(TokenKind.NUMBER, "2", 0),
        Token(TokenKind.DICE, "d", 1),
        Token(TokenKind.NUMBER, "6", 2),
        Token(TokenKind.PLUS, "+", 3),
        Token(TokenKind.NUMBER, "3", 4),
    ]


def test_every_token_kind_is_recognised():
    assert kinds("(1d6! + 2) * 3 - 4") == [
        TokenKind.LPAREN,
        TokenKind.NUMBER,
        TokenKind.DICE,
        TokenKind.NUMBER,
        TokenKind.EXPLODE,
        TokenKind.PLUS,
        TokenKind.NUMBER,
        TokenKind.RPAREN,
        TokenKind.STAR,
        TokenKind.NUMBER,
        TokenKind.MINUS,
        TokenKind.NUMBER,
    ]
    assert kinds("kh kl dh dl") == [
        TokenKind.KEEP_HIGH,
        TokenKind.KEEP_LOW,
        TokenKind.DROP_HIGH,
        TokenKind.DROP_LOW,
    ]


def test_tokens_carry_their_position_and_spaces_are_skipped():
    assert [token.pos for token in tokenize("4d6dl1 + 2")] == [0, 1, 2, 3, 5, 7, 9]


def test_multi_digit_number_is_one_token():
    assert tokenize("12d100") == [
        Token(TokenKind.NUMBER, "12", 0),
        Token(TokenKind.DICE, "d", 2),
        Token(TokenKind.NUMBER, "100", 3),
    ]


def test_uppercase_letters_tokenize_like_lowercase():
    assert kinds("4D6 DL 1") == kinds("4d6dl1")
    assert tokenize("DL") == [Token(TokenKind.DROP_LOW, "DL", 0)]


def test_unknown_character_raises_with_its_position():
    with pytest.raises(DiceSyntaxError) as excinfo:
        tokenize("2d6 # 3")
    assert excinfo.value.pos == 4

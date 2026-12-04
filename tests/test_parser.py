import pytest

from dice_dsl.ast import BinaryOp, Dice, Negate, Number
from dice_dsl.parser import parse
from dice_dsl.tokens import DiceSyntaxError


def test_number_parses_to_a_number_node():
    assert parse("42") == Number(42)


def test_multiplication_binds_tighter_than_addition():
    assert parse("1 + 2 * 3") == BinaryOp("+", Number(1), BinaryOp("*", Number(2), Number(3)))


def test_parentheses_override_precedence():
    assert parse("(1 + 2) * 3") == BinaryOp("*", BinaryOp("+", Number(1), Number(2)), Number(3))


def test_subtraction_groups_from_the_left():
    assert parse("10 - 2 - 3") == BinaryOp("-", BinaryOp("-", Number(10), Number(2)), Number(3))


def test_unary_minus_binds_tighter_than_multiplication():
    assert parse("-3 * 2") == BinaryOp("*", Negate(Number(3)), Number(2))


def test_missing_closing_parenthesis_raises_at_the_end():
    with pytest.raises(DiceSyntaxError) as excinfo:
        parse("(1 + 2")
    assert excinfo.value.pos == 6


def test_stray_closing_parenthesis_raises_at_its_position():
    with pytest.raises(DiceSyntaxError) as excinfo:
        parse("1 + 2)")
    assert excinfo.value.pos == 5


def test_dice_term_parses_to_a_dice_node():
    assert parse("3d6") == Dice(3, 6)


def test_zero_dice_is_rejected_at_the_count():
    with pytest.raises(DiceSyntaxError) as excinfo:
        parse("0d6")
    assert excinfo.value.pos == 0
    with pytest.raises(DiceSyntaxError):
        parse("00d6")


def test_zero_sides_is_rejected_at_the_sides():
    with pytest.raises(DiceSyntaxError) as excinfo:
        parse("2d0")
    assert excinfo.value.pos == 2

from dice_dsl.lang.ast import BinaryOp, Dice, Expr, Negate, Number

STRENGTH: dict[str, int] = {
    "+": 1,
    "-": 1,
    "*": 2,
}


def _wrapped(node: Expr, needs_brackets: bool) -> str:
    text = to_text(node)
    return f"({text})" if needs_brackets else text


def to_text(expr: Expr) -> str:
    """Return the standard spelling of the tree, which `parse` turns back into the same tree.

    Brackets appear only where leaving them out would change the tree.
    """
    match expr:
        case Number(value):
            return str(value)
        case Dice(count, sides, explode, select):
            text = f"{count}d{sides}{'!' if explode else ''}"
            if select is not None:
                text += f"{select.kind}{select.count}"
            return text
        case Negate(operand):
            return f"-{_wrapped(operand, isinstance(operand, BinaryOp))}"
        case BinaryOp(op, left, right):
            left_needs = isinstance(left, BinaryOp) and STRENGTH[left.op] < STRENGTH[op]
            right_needs = isinstance(right, BinaryOp) and STRENGTH[right.op] <= STRENGTH[op]
            return f"{_wrapped(left, left_needs)} {op} {_wrapped(right, right_needs)}"
        case _:
            raise ValueError("Unknown expression")

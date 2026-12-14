import json
import random
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TextIO

import click

from dice_dsl.corpus.describe import describe
from dice_dsl.corpus.generate import random_roll
from dice_dsl.lang.printer import to_text

VALIDATION_SHARE: float = 0.1
CATEGORIES: tuple[str, ...] = ("natural", "typed", "game", "typos", "wordy")


class HeldOutError(ValueError): ...


class PairError(ValueError): ...


@dataclass(frozen=True)
class HeldOutLine:
    request: str
    accepted: tuple[str, ...]
    category: str


@dataclass(frozen=True)
class Pair:
    text: str
    notation: str


def load_held_out(file: TextIO) -> list[HeldOutLine]:
    """Read one held-out line per JSON line, skipping blank lines.

    Raise HeldOutError, naming the line number, for broken JSON, a missing field,
    an unknown category or an invalid accepted list.
    """
    held_out = []
    for index, line in enumerate(file, start=1):
        if not line.strip():
            continue
        held_out.append(_held_out_line(line, index))

    return held_out


def _held_out_line(line: str, index: int) -> HeldOutLine:
    try:
        hold_out = json.loads(line)
    except json.JSONDecodeError as error:
        raise HeldOutError(f"A JSON error on line {index}. Error: {error}") from error
    accepted = hold_out.get("accepted")
    if not isinstance(accepted, list) or not accepted:
        raise HeldOutError(f"Error on line {index}. Accepted is not a valid list.")
    category = hold_out.get("category")
    if category not in CATEGORIES:
        raise HeldOutError(f"Error on line {index}. Unknown category: {category}")
    try:
        return HeldOutLine(request=hold_out["request"], accepted=tuple(accepted), category=category)
    except (KeyError, ValueError) as error:
        raise HeldOutError(f"Error on line {index}. Error: {error}") from error


def make_pairs(rng: random.Random, pair_count: int) -> list[Pair]:
    """Draw pair_count rolls and return the unique pairs, in the order drawn."""
    pairs = []
    for _ in range(pair_count):
        roll = random_roll(rng)
        pairs.append(Pair(text=describe(roll, rng), notation=to_text(roll)))
    return list(dict.fromkeys(pairs))


def split_pairs(pairs: Sequence[Pair], rng: random.Random) -> tuple[list[Pair], list[Pair]]:
    """Return (training, validation); every pair of one notation lands on the same side."""
    notations = dict.fromkeys(pair.notation for pair in pairs)
    held_out: set[str] = set()
    for notation in notations:
        if rng.random() < VALIDATION_SHARE:
            held_out.add(notation)
    validation = [pair for pair in pairs if pair.notation in held_out]
    training = [pair for pair in pairs if pair.notation not in held_out]
    return training, validation


def read_pairs(file: TextIO) -> list[Pair]:
    """Return the pairs of a file, one per JSON line.

    Raise PairError, naming the line number, for broken JSON or a line that is not a pair.
    """
    pairs = []
    for index, line in enumerate(file, start=1):
        try:
            pairs.append(Pair(**json.loads(line)))
        except (json.JSONDecodeError, TypeError) as error:
            raise PairError(f"Error on line {index}. Not a pair of text and notation: {error}") from error
    return pairs


def write_pairs(pairs: Iterable[Pair], file: TextIO) -> None:
    """Write one JSON object per line."""
    for pair in pairs:
        file.write(json.dumps(asdict(pair)) + "\n")


@click.command("make-data")
@click.option(
    "--seed",
    type=int,
    default=42,
    show_default=True,
    help="A seed to ensure reproducible data generation.",
)
@click.option(
    "--pairs",
    type=int,
    default=50_000,
    show_default=True,
    help="The number of pairs to generate.",
)
@click.option(
    "--out",
    type=click.Path(path_type=Path),
    default=Path("data"),
    show_default=True,
    help="The path to the directory the data will be written to.",
)
def make_data_command(seed: int, pairs: int, out: Path) -> None:
    """Generate training pairs and write them as train.jsonl and validation.jsonl."""
    rng = random.Random(seed)
    made_pairs = make_pairs(rng, pairs)
    training, validation = split_pairs(made_pairs, rng)
    out.mkdir(parents=True, exist_ok=True)
    train_path = out / "train.jsonl"
    with open(train_path, "w") as training_data:
        write_pairs(training, training_data)
    validation_path = out / "validation.jsonl"
    with open(validation_path, "w") as validation_data:
        write_pairs(validation, validation_data)
    print(f"Training pairs: {len(training)}")
    print(f"Validation pairs: {len(validation)}")

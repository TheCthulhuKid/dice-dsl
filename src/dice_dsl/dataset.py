import argparse
import json
import random
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TextIO

from dice_dsl.describe import describe
from dice_dsl.generate import random_roll
from dice_dsl.printer import to_text

VALIDATION_SHARE: float = 0.1


@dataclass(frozen=True)
class Pair:
    text: str
    notation: str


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


def write_pairs(pairs: Iterable[Pair], file: TextIO) -> None:
    """Write one JSON object per line."""
    for pair in pairs:
        file.write(json.dumps(asdict(pair)) + "\n")


def _build_parser() -> argparse.ArgumentParser:
    arg_parser = argparse.ArgumentParser(prog="make-data")
    arg_parser.add_argument(
        "--seed", type=int, default=42, help="A seed to ensure reproducible data generation. Default is 42"
    )
    arg_parser.add_argument(
        "--pairs", type=int, default=50_000, help="The number of pairs to generate. Default is 50k"
    )
    arg_parser.add_argument(
        "--out",
        default="data",
        help="The path to the directory the data will be written to. Default is 'data'",
    )
    return arg_parser


def main(argv: Sequence[str] | None = None) -> int:
    """make-data [--seed N] [--pairs N] [--out DIR]"""
    arg_parser = _build_parser()
    args = arg_parser.parse_args(argv)
    rng = random.Random(args.seed)
    pairs = make_pairs(rng, args.pairs)
    training, validation = split_pairs(pairs, rng)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    train_path = out / "train.jsonl"
    with open(train_path, "w") as training_data:
        write_pairs(training, training_data)
    validation_path = out / "validation.jsonl"
    with open(validation_path, "w") as validation_data:
        write_pairs(validation, validation_data)
    print(f"Training pairs: {len(training)}")
    print(f"Validation pairs: {len(validation)}")
    return 0

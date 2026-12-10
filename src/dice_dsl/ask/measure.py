import argparse
import sys
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import torch

from dice_dsl.ask.train import load_model
from dice_dsl.ask.translate import TranslationError, greedy, translate
from dice_dsl.corpus.dataset import HeldOutError, HeldOutLine, Pair, PairError, load_held_out, read_pairs
from dice_dsl.corpus.scoring import Score, score_tree
from dice_dsl.lang.ast import Expr

type Translate = Callable[[str], Expr]


@dataclass(frozen=True)
class Result:
    category: str
    score: Score


@dataclass(frozen=True)
class Tally:
    count: int
    parsed: int
    matched: int


def measure(lines: Iterable[HeldOutLine], translate: Translate) -> list[Result]:
    results = []
    for line in lines:
        try:
            tree = translate(line.request)
            score = score_tree(tree, line.accepted)
        except TranslationError:
            score = Score(parses=False, matches=False)
        results.append(Result(line.category, score))
    return results


def tally(results: Sequence[Result]) -> Tally:
    return Tally(
        count=len(results),
        parsed=sum(result.score.parses for result in results),
        matched=sum(result.score.matches for result in results),
    )


def by_category(results: Sequence[Result]) -> dict[str, Tally]:
    categories: dict[str, list[Result]] = defaultdict(list)
    for result in results:
        categories[result.category].append(result)
    return {category: tally(group) for category, group in categories.items()}


def _rate(part: int, whole: int) -> str:
    """Return a count out of its total and the percentage, such as `5/6  83%`."""
    # An empty file has no rate to show.
    percentage = f"{part / whole:.0%}" if whole else "-"
    return f"{f'{part}/{whole}':>9} {percentage:>4}"


def _row(name: str, parsed: str, matched: str, name_width: int) -> str:
    return f"{name:<{name_width}}  {parsed:>14}  {matched:>14}"


def format_table(categories: Mapping[str, Tally], total: Tally) -> str:
    """Return the table as text: a header, a row per category, then the row for all lines."""
    tallies = {**categories, "all": total}
    name_width = max(len(name) for name in ("category", *tallies))
    rows = [_row("category", "parsed", "matched", name_width)]
    for name, counts in tallies.items():
        parsed = _rate(counts.parsed, counts.count)
        matched = _rate(counts.matched, counts.count)
        rows.append(_row(name, parsed, matched, name_width))
    return "\n".join(rows)


def _build_parser() -> argparse.ArgumentParser:
    arg_parser = argparse.ArgumentParser(
        prog="measure",
        description="Ask the model every request in a file, and print how many answers parse and match.",
    )
    arg_parser.add_argument(
        "file",
        type=Path,
        help="The file of requests: held-out lines, or pairs when --pairs is given",
    )
    arg_parser.add_argument(
        "--pairs",
        action="store_true",
        help="Read the file as generated pairs (text and notation), such as data/validation.jsonl",
    )
    arg_parser.add_argument(
        "--model",
        type=Path,
        default="~/models/dice-dsl/model.pt",
        help="The file of the trained model. Default is '~/models/dice-dsl/model.pt'",
    )
    return arg_parser


def _pairs_to_lines(pairs: Iterable[Pair]) -> list[HeldOutLine]:
    return [
        HeldOutLine(request=pair.text, accepted=(pair.notation,), category="validation") for pair in pairs
    ]


def main(argv: Sequence[str] | None = None) -> int:
    """measure FILE [--pairs] [--model FILE]"""
    arg_parser = _build_parser()
    args = arg_parser.parse_args(argv)
    with args.file.open() as file:
        try:
            if args.pairs:
                pairs = read_pairs(file)
                lines = _pairs_to_lines(pairs)
            else:
                lines = load_held_out(file)
        except (HeldOutError, PairError) as error:
            advice = "try without --pairs" if args.pairs else "for a file of pairs, add --pairs"
            print(f"{args.file}: {error} ({advice})", file=sys.stderr)
            return 1
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(device)

    model = load_model(args.model.expanduser(), device)
    ask = partial(translate, next_id=greedy(model))

    results = measure(lines, ask)
    print(format_table(by_category(results), tally(results)))
    return 0

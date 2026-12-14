import sys
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import click

from dice_dsl.ask.train import DEFAULT_MODEL_PATH
from dice_dsl.ask.translate import Translate, TranslationError, load_translate
from dice_dsl.corpus.dataset import HeldOutError, HeldOutLine, Pair, PairError, load_held_out, read_pairs
from dice_dsl.corpus.scoring import Score, score_tree


@dataclass(frozen=True)
class Result:
    category: str
    score: Score


@dataclass(frozen=True)
class Tally:
    count: int
    parsed: int
    matched: int


def measure(lines: Iterable[HeldOutLine], ask: Translate) -> list[Result]:
    results = []
    for line in lines:
        try:
            tree = ask(line.request)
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


def _pairs_to_lines(pairs: Iterable[Pair]) -> list[HeldOutLine]:
    return [
        HeldOutLine(request=pair.text, accepted=(pair.notation,), category="validation") for pair in pairs
    ]


@click.command("measure")
@click.argument(
    "file_path",
    metavar="FILE",
    type=click.Path(path_type=Path),
    help="The file of requests: held-out lines, or pairs when --pairs is given",
)
@click.option(
    "--pairs",
    "as_pairs",
    is_flag=True,
    help="Read the file as generated pairs (text and notation), such as data/validation.jsonl",
)
@click.option(
    "--model",
    type=click.Path(path_type=Path),
    default=DEFAULT_MODEL_PATH,
    show_default=True,
    help="The file of the trained model.",
)
@click.pass_context
def measure_command(ctx: click.Context, file_path: Path, as_pairs: bool, model: Path) -> None:
    """Ask the model every request in a file, and print how many answers parse and match."""
    with file_path.open() as file:
        try:
            if as_pairs:
                pairs = read_pairs(file)
                lines = _pairs_to_lines(pairs)
            else:
                lines = load_held_out(file)
        except (HeldOutError, PairError) as error:
            advice = "try without --pairs" if as_pairs else "for a file of pairs, add --pairs"
            print(f"{file_path}: {error} ({advice})", file=sys.stderr)
            ctx.exit(1)
    ask = load_translate(model)

    results = measure(lines, ask)
    print(format_table(by_category(results), tally(results)))

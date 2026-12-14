import io
import json
import random
import subprocess
import sys

import pytest
from click.testing import CliRunner

from dice_dsl.corpus.dataset import (
    VALIDATION_SHARE,
    Pair,
    PairError,
    make_data_command,
    make_pairs,
    read_pairs,
    split_pairs,
    write_pairs,
)

# Enough draws that the common rolls repeat, so removing duplicates has work to do.
DRAWS = 2000


def split(seed: int) -> tuple[list[Pair], list[Pair]]:
    rng = random.Random(seed)
    return split_pairs(make_pairs(rng, DRAWS), rng)


def test_same_seed_gives_the_same_split():
    assert split(seed=1) == split(seed=1)
    assert split(seed=1) != split(seed=2)


def test_same_seed_gives_the_same_pairs_in_a_new_process():
    # String hashes change per process, so an order that comes from a set would differ here.
    code = (
        "import random; from dice_dsl.corpus.dataset import make_pairs; "
        "print(make_pairs(random.Random(1), 50))"
    )
    outputs = {
        subprocess.run(
            [sys.executable, "-c", code],
            env={"PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        for seed in ("1", "2")
    }

    assert len(outputs) == 1


def test_no_notation_is_in_both_files():
    training, validation = split(seed=3)

    assert training and validation
    assert not {pair.notation for pair in training} & {pair.notation for pair in validation}


def test_no_pair_is_written_twice():
    pairs = make_pairs(random.Random(5), DRAWS)

    assert len(pairs) == len(set(pairs))
    assert len(pairs) < DRAWS


def test_a_written_line_reads_back_as_its_pair():
    file = io.StringIO()

    write_pairs(
        [Pair(text="Roll four d6", notation="4d6"), Pair(text="a d20 plus 2", notation="1d20 + 2")], file
    )

    lines = [json.loads(line) for line in file.getvalue().splitlines()]
    assert lines == [
        {"text": "Roll four d6", "notation": "4d6"},
        {"text": "a d20 plus 2", "notation": "1d20 + 2"},
    ]


def test_read_pairs_gives_back_what_write_pairs_wrote():
    pairs = [Pair(text="Roll four d6", notation="4d6"), Pair(text="a d20 plus 2", notation="1d20 + 2")]
    file = io.StringIO()
    write_pairs(pairs, file)
    file.seek(0)

    assert read_pairs(file) == pairs


def test_validation_gets_about_its_share_of_the_pairs():
    training, validation = split(seed=6)

    share = len(validation) / (len(training) + len(validation))
    assert VALIDATION_SHARE / 2 < share < VALIDATION_SHARE * 2


def test_a_line_that_is_not_a_pair_raises():
    file = io.StringIO('{"text": "roll a d6", "notation": "1d6"}\n{"request": "roll a d6"}\n')

    with pytest.raises(PairError):
        read_pairs(file)


def test_make_data_writes_the_two_files(tmp_path):
    result = CliRunner().invoke(make_data_command, ["--pairs", "20", "--out", str(tmp_path)])

    assert result.exit_code == 0
    assert (tmp_path / "train.jsonl").read_text() != ""
    assert (tmp_path / "validation.jsonl").exists()

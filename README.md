# dice-dsl

A small dice-rolling language with a `roll` command. It is written by hand as a learning project:
a tokenizer, a recursive descent parser and an evaluator, with no parsing library.

```console
$ roll "4d6dl1 + 2"
4d6dl1: 3 (2) 4 6
Total: 15
```

## Running it

The project uses [uv](https://docs.astral.sh/uv/) and Python 3.15.

```sh
uv sync
uv run roll "4d6dl1 + 2"
```

`--seed` takes a whole number and makes the same dice come up every time:

```sh
uv run roll "4d6dl1 + 2" --seed 7
```

`--thresholds` takes two whole numbers and names the total as an outcome, as in Powered by the
Apocalypse (PbtA) games. A total below the first number is a fail, from the first number it is a
partial, and from the second number it is a success. The second number must be higher than the first.

```console
$ roll "2d10 + 2" --thresholds 10 15 --seed 7
2d10: 6 3
Total: 11
Outcome: partial
```

### Quoting the expression

Put the expression in quotes so the shell passes it on as one piece.

- **Use single quotes when the expression contains `!`.** In bash, `!` inside double quotes starts
  history expansion, and the command fails with `event not found` before `roll` ever runs.

  ```sh
  uv run roll '4d6!dl1'
  ```

- **Put `--` first when the expression starts with `-(`.** Otherwise it is taken for an option.

  ```sh
  uv run roll -- '-(2d6)'
  ```

## Syntax

Letters can be upper or lower case, and spaces are allowed anywhere between the parts, so
`4D6 DL 1` means the same as `4d6dl1`.

| You write | Meaning |
|---|---|
| `3d6` | Roll 3 dice with 6 sides and add them up. The number of dice must be written: `1d6`, not `d6`. |
| `3d6!` | Exploding dice: a die that shows its maximum rolls one more die, which can explode too. |
| `2d20kh1` | Keep the highest 1 die. |
| `2d20kl1` | Keep the lowest 1 die. |
| `4d6dh1` | Drop the highest 1 die. |
| `4d6dl1` | Drop the lowest 1 die. |
| `4d6!dl1` | Explode first, then drop. The `!` always comes straight after the sides. |
| `+`, `-`, `*` | Arithmetic, with `*` before `+` and `-`. |
| `( )` | Brackets, as in `(2d10 + 3) * 2`. |
| `-2d6` | A minus in front negates what follows. |

The limits:

- A dice term rolls at least 1 die and at most 100, and a die has at least 2 sides and at most 100.
- A dice term takes one keep or drop, and its number is at least 1 and no more than the number of
  dice written.
- One die can cause at most 100 extra dice by exploding.
- There is no division.

### The standard spelling

Every expression has one standard spelling: lower case, no spaces inside a dice term, one space each
side of `+`, `-` and `*`, and brackets only where they change the meaning. `4D6 dl 1+2` and
`4d6dl1 + 2` are the same expression, and `(2 * 3) + 1` is `2 * 3 + 1`.

## Reading the output

Each dice term gets a line with every die in the order it was rolled, followed by the total.

```console
$ roll '6d6!' --seed 2
6d6!: 1 1 1 3 2 6! 6! 3
Total: 23
```

- **`(2)`** is a die that was dropped. It does not count towards the total.
- **`6!`** is a die that exploded. The die after it is the extra one it caused.
- The label at the start of the line is the dice term in its standard spelling, so `4D6 ! DL 1` is
  labelled `4d6!dl1`.

## Errors

A mistyped expression is printed back with a caret under the problem and a message saying what
was expected. The message goes to standard error and the exit code is 2. A bad option, such as
thresholds in the wrong order, also exits with 2.

```console
$ roll '4d6dl1!'
4d6dl1!
      ^
'!' goes once, straight after the sides, as in 4d6!dl1
```

## Making training data

`make-data` writes pairs of an English sentence and the notation it means, for training a model later.
Each line of a file is one JSON object:

```json
{"text": "D 6, 4 of 'em throw the lowest away", "notation": "4d6dl1"}
```

```console
$ uv run make-data
Training pairs: 20236
Validation pairs: 2059
```

- The files are `data/train.jsonl` and `data/validation.jsonl`. They are not committed.
- About a tenth of the expressions go to validation, and no expression is in both files.
- `--seed` (default 42) repeats the same files, `--pairs` (default 50000) is how many rolls are drawn
  before duplicates are removed, and `--out` (default `data`) is the folder.

### The held-out set

`heldout/look.jsonl` and `heldout/score.jsonl` hold 30 requests each, written by hand in wording
`make-data` does not produce. They are what a model is measured against. Each line has the request,
every notation accepted for it, and a category:

```json
{"request": "two d10, keep the best", "accepted": ["2d10kh1", "2d10dl1"], "category": "natural"}
```

- The categories are `natural`, `typed`, `game`, `typos` and `wordy`, six lines of each per file.
- "Advantage" means one extra die and drop the lowest; "disadvantage" drops the highest.
- `look.jsonl` may be read to see what a model gets wrong. `score.jsonl` is only scored.
- An answer is scored as a tree, not as text: `4D6 DL 1` matches `4d6dl1`. Two notations for the same
  roll, such as `4d6dl1` and `4d6kh3`, are different trees, which is why a line lists every accepted one.

## Training the model

`train` teaches a small model, from nothing, to turn the English of a pair into its notation. It reads
the files `make-data` wrote and needs the `model` dependency group (see Development).

```console
$ uv run train --steps 3000
cuda
step   100  training 0.7671  validation 0.7531
...
step  3000  training 0.0010  validation 0.0008
/home/you/models/dice-dsl/model.pt
```

- The first line is the device: `cuda` when a GPU is found, otherwise `cpu`. It goes to standard error.
- Each loss line is one batch of 64 pairs, so the numbers jump about; read the trend. Lower is better.
  A line is printed every 100 steps and after the last step.
- `--steps` (default 3000) is how many batches to train on, `--data` (default `data`) is the folder with
  the two files, and `--out` (default `~/models/dice-dsl/model.pt`) is where the model is saved.
- A run overwrites the file at `--out`. The model is kept outside the repository on purpose.
- The validation pairs are written by the same templates as the training pairs, so a low validation
  loss does not yet say how the model does on other wording. The held-out set is for that.

## Measuring the model

`measure` asks the trained model every request in a file and prints a table: how many answers parse,
and how many have the tree of an accepted answer. It needs the `model` dependency group too.

```console
$ uv run measure heldout/look.jsonl
cuda
category          parsed         matched
natural         6/6 100%        2/6  33%
typed           5/6  83%        1/6  17%
game            6/6 100%        0/6   0%
typos           5/6  83%        2/6  33%
wordy           6/6 100%        0/6   0%
all           28/30  93%       5/30  17%
$ uv run measure data/validation.jsonl --pairs
cuda
category            parsed         matched
validation  2041/2042 100%  2027/2042  99%
all         2041/2042 100%  2027/2042  99%
```

- The first line printed is the device, on standard error, so `measure FILE > table.txt` saves only the
  table: one row per category and a last row, `all`, for the file.
- Each cell is a count and a whole percentage, such as `4/6  67%`. A category of the held-out set has
  six lines, so read the counts: one line is 17 points.
- `parsed` only says the answer is valid notation. `matched` is the one that says it is the right roll.
- These are the numbers of the first trained model. It matches 99% of the validation pairs, which the
  same templates wrote as its training pairs, and 5 of the 30 held-out requests: it learned the
  templates, not yet the wording outside them.
- `--pairs` says the file holds generated pairs (`text` and `notation`), which get the one category
  `validation`. Without it the file is read as held-out lines.
- `--model` (default `~/models/dice-dsl/model.pt`) is the model to ask.
- A file of the wrong shape prints one line naming the file and the line, and exits with 1.

## Asking in English

`roll --ask` takes the request in plain English. The trained model turns it into notation, `roll` shows
that notation in its standard spelling, and it rolls only after you say yes. It needs the `model`
dependency group and a model made by `train`.

```console
$ uv run roll --ask "roll four d6 drop the lowest" --seed 7
cuda
Roll 4d6dl1? [y/N] y
4d6dl1: 3 (2) 4 6
Total: 13
```

- Read the expression before you answer. The model can be wrong and still write valid notation, and
  after the roll a wrong expression looks like any other result.
- Only `y` or `yes` rolls. Anything else, plain Enter included, rolls nothing and exits with 0. So
  does running it with no terminal to answer.
- A request the model cannot turn into notation prints the reason to standard error and exits with 1.
  That covers a request over 95 characters, a character the model does not know (letters, digits,
  space and `' , + - .` are known, so a `?` is not), and an answer that is not valid notation or
  breaks a limit.
- `--model` (default `~/models/dice-dsl/model.pt`) is the model to ask. `--seed` and `--thresholds`
  work as without `--ask`.
- The model always picks its most likely answer, so asking again gives the same expression.
- `roll` without `--ask` does not load PyTorch and works without the `model` group.

## Development

The `model` group holds PyTorch, which only the model code under `ask/` needs. It is a large download.

```sh
uv sync --locked --group dev --group model
.venv/bin/python -m pytest
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
```

The code is in `src/dice_dsl/`, in one package per concern: `lang/` is the dice language, `corpus/` makes and
scores the training data, `ask/` is for the model, and `cli.py` is the `roll` command.

| Module | Job |
|---|---|
| `lang/tokens.py` | Turns the text into tokens, each with its position. |
| `lang/ast.py` | The tree nodes: numbers, arithmetic and dice terms. |
| `lang/parser.py` | Builds the tree from the tokens and reports syntax errors with a position. |
| `lang/evaluate.py` | Rolls a tree with a random generator that is passed in. |
| `lang/printer.py` | Turns a tree back into its standard spelling. |
| `lang/thresholds.py` | Names a total as fail, partial or success. |
| `cli.py` | The `roll` command: reads the arguments and prints the result or the error. |
| `corpus/generate.py` | Makes random rolls, weighted towards the ones people make. |
| `corpus/describe.py` | Says a roll in English, in one of several wordings. |
| `corpus/dataset.py` | The `make-data` command: makes, splits, writes and reads the pairs. Also loads the held-out set. |
| `corpus/scoring.py` | Scores an answer's tree: is it one of the accepted trees. |
| `ask/chars.py` | The table of characters a model reads and writes, and how a pair becomes numbers. |
| `ask/model.py` | The network: a small decoder-only transformer over characters. |
| `ask/train.py` | The `train` command: batches, the loss on the answer, the loop, saving and loading. |
| `ask/translate.py` | Asks a trained model for a notation one character at a time and parses the answer into a tree. |
| `ask/measure.py` | The `measure` command: runs a file of requests through the model and counts what parses and matches. |

# dice-dsl

A small dice-rolling language with a `dice-dsl` command, and `roll` as the short name for rolling.
It is written by hand as a learning project:
a tokenizer, a recursive descent parser and an evaluator, with no parsing library. A small model,
trained from nothing on generated sentences, lets you ask for a roll in English (`roll --ask`).
A second small language, for [random tables](#random-tables), has the dice language inside it.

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

Everything is one command, `dice-dsl`, with a subcommand for each job. `roll` is `dice-dsl roll` under
a short name, with the same options and the same dice.

```console
$ uv run dice-dsl --help
Usage: dice-dsl [OPTIONS] COMMAND [ARGS]...

  Dice-rolling tools. Each command below has a --help of its own.

Options:
  --help  Show this message and exit.

Commands:
  make-data  Generate training pairs and write them as train.jsonl and...
  measure    Ask the model every request in a file, and print how many...
  roll       Roll dice written in dice notation, or with --ask in plain...
  table      Roll on a random table from a table file, or add a new table...
  train      Train the model on the generated pairs and save it.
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

- **An expression may start with a minus.** It is not taken for an option, so no `--` is needed.

  ```sh
  uv run roll '-(2d6)'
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

## Random tables

`dice-dsl table` rolls on a table from a table file. An entry can roll dice and can roll on another table.

```console
$ dice-dsl table examples/city.tbl encounter --seed 7
a watchman who wants 6 coins, or else a chase through the market in rain
```

```sh
uv run dice-dsl table examples/city.tbl encounter
```

It takes the file, then the name of the table to roll on. `--seed` works as it does for `roll`, and goes
after the file and the name. `dice-dsl table roll FILE TABLE` is the same command written out; `roll` can be
left out because a first word that is not `roll`, `new` or `list` is taken as the file. A file that is
itself called by one of those words is written as `./roll`, `./new` or `./list`.

### Writing a table file

A file holds one or more tables. [examples/city.tbl](examples/city.tbl) has three:

```text
table encounter
  3 | a pack of {1d4+1} stray dogs
  2 | {weather}, and the street is empty
  2 | a watchman who wants {2d6} coins, or else {trouble}
  1 | nothing moves
end

table weather
  2 | rain
  1 | fog that costs you {1d6} hours
end

table trouble
  2 | a night in the cells
  1 | a chase through the market in {weather}
end
```

- **A table** starts with `table` and its name on one line and ends with `end` on a line of its own.
  Blank lines and indentation do not matter.
- **An entry** is one line: a weight, a `|` and the text. The weight is a whole number above zero, and
  an entry with weight 3 comes up three times as often as one with weight 1. Without a `|` the whole
  line is the text and the weight is 1.
- **Dice in braces** are rolled and replaced by their total. Anything `roll` accepts works, as long as
  it starts with a digit, `(` or `-`: write `{1d6}`, not `{d6}`.
- **A name in braces** is replaced by a roll on that table. The table may stand further down in the
  file. A table name therefore cannot start with a digit, `(` or `-`.
- **Not supported:** braces inside braces, a literal `{` or `}` in the text, and a table that leads
  back to itself, also when another entry would end the loop.

### Errors in a table file

The whole file is checked before anything is rolled, so a mistake in any table stops the command, not
only one in the table asked for. The error names the file, the line and the column, and shows the line
with a caret under the problem. A misspelt table name comes with the closest name in the file, and a
loop with the tables that form it.

```console
$ dice-dsl table city.tbl weather
city.tbl:4:50: Unknown table reference
  2 | a watchman who wants {2d6} coins, or else {truoble}
                                                 ^
Did you mean 'trouble'?
```

Errors go to standard error. The exit code is 2 for a broken file or a bad option, and 1 for a file
that cannot be read or a table name that is not in the file; that message lists the tables that are.

### Adding a table at the prompts

`dice-dsl table new` asks for a table's name, then for its entries and their weights, and adds the table
to the end of the file. A file that does not exist yet is created.

```console
$ dice-dsl table new examples/city.tbl
Table name: rumour
Entry (empty line to finish): {wether} is coming, says everyone
  Unknown table reference
  Did you mean 'weather'?
Entry (empty line to finish): {weather} is coming, says everyone
Weight [1]: 2
Entry (empty line to finish): the bridge toll doubles in {1d4} days
Weight [1]:
Entry (empty line to finish):
Added table rumour (2 entries) to examples/city.tbl
```

- **Every answer is checked as it is typed**, by the rules a table file has: the name, the braces, the
  dice, and the references to the tables already in the file. An answer that cannot be used is asked again,
  and what was typed before is kept.
- **An empty weight is 1.** An empty entry ends the asking.
- **The rest of the file is left as it was written.** The new table is added in the standard spelling:
  two spaces of indent, and every entry with its weight.
- **Nothing is written** when no entry is given, when the asking is stopped with Ctrl-C, or when the file
  is already broken. A broken file is reported as `dice-dsl table` reports it, before any question.

The exit code is 0 for a table added, 1 for a file that cannot be read or written, no entry or Ctrl-C,
and 2 for a broken file.

### Adding a table from a list

For a list of entries that already exists, `--name` and `--from` take the place of the prompts. The list
is a plain text file with one entry per line:

```text
a purse with {2d6} coins
3,a ring
a map, torn in half
```

```console
$ dice-dsl table new examples/city.tbl --name loot --from loot.txt
Added table loot (3 entries) to examples/city.tbl
```

- **A line that starts with a number and a comma has that number as its weight:** `3,a ring`. Every
  other line is all text with the weight 1, so a comma inside an entry is kept.
- **An entry that itself starts with a number and a comma** needs its weight written out:
  `1,1, 2 or 3 goblins`.
- **Blank lines are skipped.**
- **The entries are checked as at the prompts**, and one that cannot be used refuses the whole list. It
  is shown with its number, counted without the blank lines:

  ```console
  $ dice-dsl table new examples/city.tbl --name loot --from loot.txt
  Unknown table reference
  Entry 3: 1,{wether} gear
  Did you mean 'weather'?
  ```

- **`--name` and `--from` go together.** One without the other is refused with exit code 2.

The exit codes are those of the prompts: a list that cannot be read, has no entries or has one that
cannot be used is 1, and nothing is written.

### Listing a file's tables

`dice-dsl table list` prints the name of every table in a file with its number of entries, in the order
the file has them:

```console
$ dice-dsl table list examples/city.tbl
encounter (4 entries)
weather (2 entries)
trouble (2 entries)
```

A file with no tables prints nothing. The exit code is 0 for the list, 1 for a file that cannot be read
and 2 for a broken file, which is reported as `dice-dsl table` reports it and lists nothing.

### Why tables are text files

Tables are kept in plain text files and nowhere else: a file can be read, written by hand, compared and
kept in git, and the commands above check it before anything is rolled or added. A database is a
possible later addition, for searching across many tables or changing one entry in place. If it comes,
the table files stay the source and the database is filled from them.

## Making training data

`dice-dsl make-data` writes pairs of an English sentence and the notation it means, for training a
model later. Each line of a file is one JSON object:

```json
{"text": "D 6, 4 of 'em throw the lowest away", "notation": "4d6dl1"}
{"text": "For damage, 6d100 kh 2 please!", "notation": "6d100kh2"}
{"text": "Roll a six-sided die with disadvantage", "notation": "2d6kl1"}
```

```console
$ uv run dice-dsl make-data
Training pairs: 37572
Validation pairs: 2937
```

One roll is said in many ways, so the model meets more than one wording:

- **Words and digits:** `four six sided dice`, `4 d 6`, `4d6`.
- **Synonyms:** `drop the lowest`, `lose the lowest`, `drop the worst die`, `plus 3`, `with a bonus of 3`.
- **Typed selectors:** `4d6 dl1`, `4d6 dl 1`, `4d6 drop lowest 1`.
- **Game terms:** a roll that keeps all its dice but one is sometimes called by the smaller roll
  "with advantage" (highest kept) or "with disadvantage" (lowest kept): `3d12 with advantage` is `4d12kh3`.
- **Words around the roll:** about two sentences in three get a lead-in, a trailer or both, such as
  `Can I get ... please?`. A sentence never grows past 95 characters, the longest request the model takes.
- **Typos:** about one sentence in seven has a dropped letter or two swapped neighbours, in a word of
  four or more letters. Numbers, written as digits or as words, are never misspelt.

- The files are `data/train.jsonl` and `data/validation.jsonl`. They are not committed.
- About a tenth of the expressions go to validation, and no expression is in both files.
- `--seed` (default 42) repeats the same files, `--pairs` (default 50000) is how many rolls are drawn
  before duplicates are removed, and `--out` (default `data`) is the folder.

### The held-out set

`heldout/look.jsonl` (60 requests) and `heldout/score.jsonl` (30 requests) are written by hand in wording
`make-data` does not produce. They are what a model is measured against. Each line has the request,
every notation accepted for it, and a category:

```json
{"request": "two d10, keep the best", "accepted": ["2d10kh1", "2d10dl1"], "category": "natural"}
```

- The categories are `natural`, `typed`, `game`, `typos` and `wordy`: twelve lines of each in
  `look.jsonl` and six of each in `score.jsonl`.
- "Advantage" means one extra die and drop the lowest; "disadvantage" drops the highest.
- `look.jsonl` may be read to see what a model gets wrong. `score.jsonl` is only scored.
- An answer is scored as a tree, not as text: `4D6 DL 1` matches `4d6dl1`. Two notations for the same
  roll, such as `4d6dl1` and `4d6kh3`, are different trees, which is why a line lists every accepted one.

## Training the model

`dice-dsl train` teaches a small model, from nothing, to turn the English of a pair into its notation.
It reads the files `make-data` wrote and needs the `model` dependency group (see Development).

```console
$ uv run dice-dsl train --steps 3000
cuda
step   100  training 1.1475  validation 1.1405
...
step  3000  training 0.0102  validation 0.0050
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

`dice-dsl measure` asks the trained model every request in a file and prints a table: how many answers
parse, and how many have the tree of an accepted answer. It needs the `model` dependency group too.

```console
$ uv run dice-dsl measure heldout/look.jsonl
cuda
category          parsed         matched
natural       12/12 100%       9/12  75%
typed         12/12 100%      10/12  83%
game          12/12 100%       7/12  58%
typos         11/12  92%      10/12  83%
wordy         11/12  92%       2/12  17%
all           58/60  97%      38/60  63%
$ uv run dice-dsl measure data/validation.jsonl --pairs
cuda
category            parsed         matched
validation  2930/2937 100%  2843/2937  97%
all         2930/2937 100%  2843/2937  97%
```

- The first line printed is the device, on standard error, so `dice-dsl measure FILE > table.txt` saves only the
  table: one row per category and a last row, `all`, for the file.
- Each cell is a count and a whole percentage, such as `4/6  67%`. A category has twelve lines in
  `look.jsonl` and six in `score.jsonl`, so read the counts: one line is 8 points or 17.
- `parsed` only says the answer is valid notation. `matched` is the one that says it is the right roll.
- These are the numbers of the current model. What they mean, and how the model got there, is in
  "How well the model does" below.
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
  space and `' , + - . ? !` are known, so a `*` is not), and an answer that is not valid notation or
  breaks a limit.
- `--model` (default `~/models/dice-dsl/model.pt`) is the model to ask. `--seed` and `--thresholds`
  work as without `--ask`.
- The model always picks its most likely answer, so asking again gives the same expression.
- `roll` without `--ask` does not load PyTorch and works without the `model` group.

## How well the model does

On requests it has never seen, written by hand, the model gives the right roll for 19 of 30 (63%).
Every one of the 30 answers was valid notation, so 11 were valid and wrong.

### The method

- **The data is generated.** `make-data` draws random rolls and says each one in English from
  templates: 37,572 training pairs and 2,937 validation pairs. No sentence was collected from anywhere.
- **The model is trained from nothing.** It is a decoder-only transformer over characters with
  1,821,742 parameters (4 layers, width 192, 4 heads, 128 characters of context). No pretrained model
  is used at any point. It reads the request one character at a time and writes the notation the same
  way, always taking its most likely next character.
- **It is measured on wording the templates do not produce.** The two held-out files are written by
  hand, and a test fails if `make-data` ever writes one of their requests. `look.jsonl` was read
  freely while the templates were improved. `score.jsonl` was not read, and it was scored once, after
  the templates were frozen.
- **An answer counts when its tree is an accepted tree.** Valid notation for the wrong roll counts
  as parsed and not as matched.

### Two models

The first model learned the first templates: a roll said in words or digits, a keep or drop, a plus
or minus. The second learned the templates described under "Making training data", which add
synonyms, typed selectors, game terms, words around the roll and typos. Nothing else changed but the
length of the run and two characters, `?` and `!`, that the model can now read.

Requests matched, by category:

| Category | `look` first | `look` second | `score` first | `score` second |
|---|---|---|---|---|
| natural | 3/12 | 9/12 | 1/6 | 3/6 |
| typed | 2/12 | 10/12 | 2/6 | 5/6 |
| game | 1/12 | 7/12 | 0/6 | 4/6 |
| typos | 5/12 | 10/12 | 4/6 | 6/6 |
| wordy | 0/12 | 2/12 | 0/6 | 1/6 |
| **all** | **11/60 (18%)** | **38/60 (63%)** | **7/30 (23%)** | **19/30 (63%)** |

Answers that were valid notation:

| | `look` first | `look` second | `score` first | `score` second |
|---|---|---|---|---|
| parsed | 57/60 | 58/60 | 29/30 | 30/30 |

On validation pairs, which the templates wrote, each model was measured on its own file: the first
matched 2027 of 2042 (99%), the second 2843 of 2937 (97%).

How to read these numbers:

- **`score` second is the result.** It is the only number no decision was made from. `look` second
  is flattered, because the new templates were written while reading that file. That the two agree
  says the templates taught kinds of wording and not those 60 lines.
- **30 lines is a small set.** 19 of 30 fits a true rate anywhere from about 45% to 80%, and a
  category has six lines, so `3/6` and `4/6` are not different results.
- **The parse rate hardly moved while the match rate tripled.** Valid notation says nothing about
  whether it is the right roll.
- **The first model's `score` column was run afterwards,** for this comparison only, when the
  templates could no longer change.
- **Training longer did not help.** The second model ran 6000 steps. A run of 3000 steps on the
  same data matched 39 of the 60 `look` lines, one more, which is noise on a set this size.
- **One person wrote the templates and the held-out lines,** so the held-out wording is still
  closer to the templates than a stranger's would be.

### Three failures

All three are from `look.jsonl`, answered by the second model.

**`Roll a set of 7d6` gives `1d6`.** The templates put words before a roll and after it, but never
between "Roll" and the dice, and they choose from 19 fixed lead-ins. The model learned those lead-ins
and not the habit of skipping words it does not know, so here it loses the number of dice. This is
the commonest failure: most of the `wordy` lines that fail have the wrong number of dice.

**`Give me 3d12 with advantage` gives `5d12kh5`.** The right answer is `4d12kh3`: one die more, keep
three. The model has the idea, since `Can I get 2d20 with advantage, please?` gives `3d20kh2`, but
the generator makes "keep or drop one die" far more often than any other number, so advantage on
more than one die is about 110 of the 37,572 training sentences. The same shows on validation: 11 of
its 27 advantage sentences fail, and many of the other misses there are a rare keep or drop number
answered with `1`.

**`roll four six-sided dice and drop the lowest` gives `4d6dl1 + 1`.** The first model said
`4d6 + 1`, so the drop is now read, but a modifier is still invented. The only place the templates
use "and" is before "add", as in `and add 3`, so "and" pulls the answer towards a `+`. Without the
"and", `roll four d6 drop the lowest` gives `4d6dl1`.

### What limits it

- **Words in the middle of a request.** Only fixed words at the two ends are in the data.
- **Rare rolls.** The generator's weights decide what the model is sure of. A wording fix does not
  reach this; the weights in `corpus/generate.py` do.
- **Dice without a count.** The language wants `1d8`, people type `d8-1`, and no template writes
  that, so the model answers `1d8` and drops the `-1`.
- **A wrong answer looks like a right one.** This is why `roll --ask` shows the expression and
  waits for a yes.

## Development

The `model` group holds PyTorch, which only the model code under `ask/` needs. It is a large download.

```sh
uv sync --locked --group dev --group model
.venv/bin/python -m pytest
.venv/bin/python -m ruff check .
.venv/bin/python -m ruff format --check .
```

The code is in `src/dice_dsl/`, in one package per concern: `lang/` is the dice language, `corpus/` makes and
scores the training data, `ask/` is for the model and `tables/` is the table language. `main.py` is the
`dice-dsl` command; each subcommand is declared with [click](https://click.palletsprojects.com/) in the
module that holds its logic, and is imported only when it is run.

| Module | Job |
|---|---|
| `lang/tokens.py` | Turns the text into tokens, each with its position. |
| `lang/ast.py` | The tree nodes: numbers, arithmetic and dice terms. |
| `lang/parser.py` | Builds the tree from the tokens and reports syntax errors with a position. |
| `lang/evaluate.py` | Rolls a tree with a random generator that is passed in. |
| `lang/printer.py` | Turns a tree back into its standard spelling. |
| `lang/thresholds.py` | Names a total as fail, partial or success. |
| `main.py` | The `dice-dsl` command: a table of its subcommands by name, each imported when it is asked for. |
| `cli.py` | The `roll` command, also `dice-dsl roll`: reads the arguments and prints the result or the error. |
| `corpus/generate.py` | Makes random rolls, weighted towards the ones people make. |
| `corpus/describe.py` | Says a roll in English, in one of several wordings. |
| `corpus/phrases.py` | The wordings `describe` chooses from, and how often it takes each kind. |
| `corpus/dataset.py` | The `make-data` command: makes, splits, writes and reads the pairs. Also loads the held-out set. |
| `corpus/scoring.py` | Scores an answer's tree: is it one of the accepted trees. |
| `ask/chars.py` | The table of characters a model reads and writes, and how a pair becomes numbers. |
| `ask/model.py` | The network: a small decoder-only transformer over characters. |
| `ask/train.py` | The `train` command: batches, the loss on the answer, the loop, saving and loading. |
| `ask/translate.py` | Asks a trained model for a notation one character at a time and parses the answer into a tree. |
| `ask/measure.py` | The `measure` command: runs a file of requests through the model and counts what parses and matches. |
| `tables/errors.py` | A position as line and column, and the errors a table file can have. |
| `tables/parser.py` | Reads a table file line by line into tables and their weighted entries. |
| `tables/template.py` | Splits an entry's text into plain text, dice and table references, and parses the dice. |
| `tables/resolve.py` | Checks the whole file before any roll: names used twice, unknown references and cycles. |
| `tables/roll.py` | Picks an entry by weight and fills in its dice and its references. |
| `tables/printer.py` | Turns tables back into their standard spelling, and adds a table to a file's text. |
| `tables/builder.py` | Builds a table from a name and rows, checks it against a file's tables, and asks for one at prompts. |
| `tables/cli.py` | The `table` command: `roll` prints a roll or the error, `new` asks for a table and adds it to the file. |

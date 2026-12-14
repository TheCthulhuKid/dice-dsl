# Plan: One command

The conventions shared by every plan are in [PLAN-overview.md](PLAN-overview.md).

dice-dsl has five scripts (`roll`, `roll-table`, `make-data`, `train`, `measure`), each with its own
`argparse` parser, and the waiting plans add `check`, `disasm` and `odds`. This plan brings them under
one `dice-dsl` command with subcommands, built with `click`. No behaviour of any command changes; only
how it is reached and how its arguments are declared. About half a day.

```
$ dice-dsl --help
$ dice-dsl roll '4d6dl1 + 2' --seed 7
$ dice-dsl table examples/city.tbl encounter
$ dice-dsl make-data --pairs 2000
$ roll '4d6dl1 + 2'            # still works, the same command under its short name
```

Three rules are particular to this plan:

- **`click` is the first runtime dependency.** Add it with `uv add click`, then read the documentation
  for the installed version before using an API; nothing here is to be taken from memory.
- **Existing tests change on purpose.** Every `main([...]) == code` test moves to click's test runner.
  That is agreed per step before a test is touched, and a moved test must assert what it asserted before.
- **A command is imported only when it runs.** `ask/model.py` imports PyTorch at the top, and
  `dice-dsl roll 2d6` must not pay for that.

1. **The group and its first command.** A `dice-dsl` group in `dice_dsl/main.py` with `table` as its only
   subcommand, the newest and smallest one. The logic stays where it is; the click function only declares
   arguments and calls it. Decide here how an exit code is returned (the functions return `int` today)
   and how a test calls a command (`CliRunner`).
   - `test_dice_dsl_table_prints_a_seeded_roll`
   - `test_help_lists_the_table_command`
2. **Lazy loading.** Subcommands are found by name and imported on use. Click documents a pattern for
   this; check it for the installed version.
   - `test_table_command_does_not_import_torch`
3. **Move `roll`.** The largest one: `--ask`, `--model`, `--thresholds` with its two numbers and the
   rule that success is higher than partial, and an expression that starts with `-(`. The `roll` script
   stays, pointing at the same click command.
   - the tests in `tests/test_cli.py` that call `main`, moved
   - `test_roll_and_dice_dsl_roll_print_the_same`
4. **Move `make-data`, `train` and `measure`.** Three small moves, one commit each.
   - the `main` tests in `tests/test_measure.py`, moved
5. **Clean up.** The old scripts leave `pyproject.toml` (all but `roll`), every `_build_parser` and
   `argparse` import is gone, and the README and `AGENTS.md` name the new commands.
   - no new tests; the checks stay green

**Decisions:**

- Decided on 14 December 2026: move to `click`, under one `dice-dsl` command.
- Step 1, still open: exit codes. `roll` uses 1 and 2 with meanings of its own, and click uses 2 for a
  usage error. `click.Path(exists=True)` would replace the hand-written missing-file check of
  `roll-table`, but turns its exit code from 1 into 2. Proposal: keep each command's codes as they are
  and decide the file check on its own.
- Step 3, still open: whether `roll` stays as a short name for good (the proposal) or only for a while.
- Left out on purpose: new options, shared options on the group (one `--seed` for all), shell
  completion and coloured output. Each is a note in miskatonic-log until this plan is done.

**Done when** every command runs as `dice-dsl <name>`, `roll` still works, `dice-dsl table` runs without
importing PyTorch, and no `argparse` is left.

**Stopping points:** after step 2 the group exists and new commands can join it, so the old scripts can
move one at a time whenever it suits.

# Plan: Table builder

The conventions shared by every plan are in [PLAN-overview.md](PLAN-overview.md).

A table file is written by hand today. This plan adds a way to build a table by giving its values (a
name, and for each entry a weight and a text) and letting the program write a file that is known to be
valid. The new idea is the other direction of a parser: from values to a tree, and from a tree back to
text. About half a day.

```
$ dice-dsl table new examples/city.tbl
Table name: rumour
Entry (empty line to finish): the bridge toll doubles in {1d4} days
Weight [1]: 2
Entry (empty line to finish): {weather} is coming, says everyone
Weight [1]:
Entry (empty line to finish):
Added table rumour (2 entries) to examples/city.tbl
```

Two rules are particular to this plan:

- **One source of truth for what is valid.** The builder does not repeat the parser's checks (a name
  that reads as dice, a weight of zero, a broken brace, an unknown reference, a cycle). It reuses them.
- **Asking is passed in.** The function that builds a table gets a `prompt` to call, as `ask` in
  `cli.py` gets `confirm`, so tests script the answers and only the command touches the terminal.

1. **Table printer.** `to_text(tables) -> str` in `tables/printer.py`, the table language's version of
   `lang/printer.py`: a literal as it is, dice through the dice printer, a reference as `{name}`. It
   prints one standard spelling, not the spacing the file had.
   - `test_prints_a_table_with_weights_and_braces`
   - `test_printed_tables_parse_back_to_the_same_tables`
2. **A table from values.** `build_table(name, rows) -> Table`, where a row is a weight and a text.
   Decide here how the parser's checks are reused: write the lines and parse them (the proposal: nothing
   to extract, positions come for free), or pull the checks out of `_header` and `_entry`.
   - `test_builds_a_table_from_a_name_and_rows`
   - `test_a_row_with_a_broken_brace_is_refused`
3. **Add to a file's tables.** `add_table(tables, new) -> list[Table]` runs `resolve` over the old tables
   and the new one, so a name used twice, an unknown reference and a cycle are refused before anything is
   written. Decide here whether the file is rewritten through the printer or the new table is appended as
   text (the proposal: append, so the author's own spacing is kept).
   - `test_added_table_may_refer_to_an_existing_one`
   - `test_a_table_name_already_in_the_file_is_refused`
4. **Ask for the values.** `ask_table(prompt) -> Table` asks for the name, then for entries and weights
   until an empty line. An answer that is refused is asked again with its error, and nothing typed so far
   is lost. `click.prompt` does the asking if the one-command plan is done; `questionary` is the option
   for arrow-key menus.
   - `test_scripted_answers_build_the_table`
   - `test_a_refused_entry_is_asked_again`
5. **The command.** `dice-dsl table new FILE` asks, adds and writes; a file that does not exist yet is
   created. Decide here what happens when the existing file is broken (proposal: refuse, with the same
   error `dice-dsl table` prints).
   - `test_new_table_is_written_and_rolls`
   - `test_broken_file_is_not_touched`
6. **Entries from a list (optional).** `dice-dsl table new FILE --name loot --from loot.txt` builds a
   table from a plain file with one entry per line, and `weight,text` lines if the weights differ. For
   long lists that already exist somewhere.
   - `test_one_entry_per_line_becomes_a_table`

**Decisions:**

- Decided on 14 December 2026: the interface is prompts for the name, the entries and the weights
  (steps 4 and 5), plus a list file (step 6). A form in a browser or a full-screen terminal form is not
  part of this plan.
- Proposed: this plan comes after [PLAN-cli-click.md](PLAN-cli-click.md), so the command is a subcommand
  from the start and `click.prompt` is there to use.
- Left out on purpose: editing or deleting a table that exists, reordering entries, and suggesting
  entries with the model. Each is a note in miskatonic-log until this plan is done.

**Done when** a table typed in at the prompts is added to a file with other tables, the file still
resolves, and the new table rolls from the command line.

**Stopping points:** after step 3 tables can be built and added from Python. After step 5 the prompts
work; step 6 is an extra.

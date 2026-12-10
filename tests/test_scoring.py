from dice_dsl.corpus.scoring import Score, score_answer, score_tree
from dice_dsl.lang.parser import parse


def test_an_answer_equal_to_the_accepted_expression_matches():
    assert score_answer("1d20 + 2", ["1d20 + 2"]) == Score(parses=True, matches=True)


def test_an_answer_equal_to_the_second_accepted_expression_matches():
    assert score_answer("4d6kh3", ["4d6dl1", "4d6kh3"]) == Score(parses=True, matches=True)


def test_another_spelling_of_the_accepted_expression_matches():
    assert score_answer("4D6 DL 1", ["4d6dl1"]) == Score(parses=True, matches=True)


def test_a_different_roll_parses_but_does_not_match():
    assert score_answer("4d6dl2", ["4d6dl1", "4d6kh3"]) == Score(parses=True, matches=False)


def test_an_answer_that_does_not_parse_scores_nothing():
    assert score_answer("roll four d6", ["4d6"]) == Score(parses=False, matches=False)


def test_a_tree_equal_to_an_accepted_expression_matches():
    assert score_tree(parse("4d6kh3"), ["4d6dl1", "4d6kh3"]) == Score(parses=True, matches=True)

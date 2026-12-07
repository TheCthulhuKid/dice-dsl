from dice_dsl.lang.thresholds import outcome_for


def test_total_below_the_first_threshold_is_a_fail():
    assert outcome_for(3, 10, 15) == "fail"
    assert outcome_for(9, 10, 15) == "fail"


def test_total_from_the_first_threshold_is_a_partial():
    assert outcome_for(10, 10, 15) == "partial"
    assert outcome_for(14, 10, 15) == "partial"


def test_total_from_the_second_threshold_is_a_success():
    assert outcome_for(15, 10, 15) == "success"
    assert outcome_for(22, 10, 15) == "success"

import torch

from dice_dsl.ask.model import DiceModel, ModelConfig, parameter_count

# Small enough to build and run in milliseconds on the CPU.
TINY = ModelConfig(vocab_size=10, context=16, width=16, layers=2, heads=2)


def test_output_has_one_score_per_character_at_every_position():
    ids = torch.zeros((3, 7), dtype=torch.long)
    assert DiceModel(TINY)(ids).shape == (3, 7, TINY.vocab_size)


def test_real_settings_have_between_1m_and_5m_parameters():
    assert 1_000_000 < parameter_count(DiceModel(ModelConfig())) < 5_000_000


def test_changing_a_later_character_does_not_change_an_earlier_output():
    torch.manual_seed(0)
    model = DiceModel(TINY).eval()
    ids = torch.randint(TINY.vocab_size, (1, 8))
    changed = ids.clone()
    changed[0, 5] = (ids[0, 5] + 1) % TINY.vocab_size
    with torch.no_grad():
        before, after = model(ids), model(changed)
    assert torch.allclose(before[0, :5], after[0, :5], atol=1e-6)
    # Guards against a model that ignores its input, which would pass the line above.
    assert not torch.allclose(before[0, 5:], after[0, 5:], atol=1e-6)

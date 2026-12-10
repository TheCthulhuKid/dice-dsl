import torch

from dice_dsl.ask.chars import decode, encode
from dice_dsl.ask.model import DiceModel, ModelConfig
from dice_dsl.ask.train import TrainConfig, load_model, make_batch, save_model, train
from dice_dsl.corpus.dataset import Pair

# Small enough to train in about a second on the CPU, with room for the longest generated pair.
TINY = ModelConfig(context=96, width=32, layers=2, heads=2)
CPU = torch.device("cpu")


def test_request_characters_are_not_targets():
    inputs, targets = make_batch([Pair(text="roll a d6", notation="1d6")], CPU)

    assert decode(inputs[0].tolist()) == "roll a d6\t1d6"
    assert targets[0, -4:].tolist() == encode("1d6\n")
    # An ignored target is any number that is not a character's position.
    assert (targets[0, :-4] < 0).all()


def test_padding_is_not_a_target():
    pairs = [Pair(text="roll a d6", notation="1d6"), Pair(text="d6", notation="1d6")]

    inputs, targets = make_batch(pairs, CPU)

    assert inputs.shape == (2, 13)
    assert targets.shape == (2, 13)
    short = targets[1]
    assert decode(short[short >= 0].tolist()) == "1d6\n"


def test_tiny_model_memorises_eight_pairs():
    torch.manual_seed(0)
    pairs = [Pair(text=f"roll {count} d6", notation=f"{count}d6") for count in range(1, 9)]
    logged = []
    config = TrainConfig(steps=100, batch_size=8, learning_rate=3e-3, log_every=50)

    train(
        DiceModel(TINY),
        pairs,
        pairs,
        config,
        torch.Generator().manual_seed(0),
        lambda *line: logged.append(line),
    )

    step, training_loss, validation_loss = logged[-1]
    assert step == 100
    assert training_loss < 0.05
    assert validation_loss < 0.05


def test_saved_model_gives_the_same_output_after_loading(tmp_path):
    torch.manual_seed(0)
    model = DiceModel(TINY)
    path = tmp_path / "model.pt"
    ids = torch.randint(TINY.vocab_size, (1, 8))

    save_model(model, TINY, path)
    loaded = load_model(path, CPU)

    with torch.no_grad():
        assert torch.equal(loaded(ids), model(ids))

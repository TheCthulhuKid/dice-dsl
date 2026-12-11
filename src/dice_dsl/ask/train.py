import argparse
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import torch
from torch import Tensor
from torch.nn.functional import cross_entropy
from torch.nn.utils.rnn import pad_sequence

from dice_dsl.ask.chars import CHARS, SEPARATOR, encode_pair
from dice_dsl.ask.model import DiceModel, ModelConfig
from dice_dsl.corpus.dataset import Pair, read_pairs

TARGET_PADDING = -100
SEED = 42


@dataclass(frozen=True)
class TrainConfig:
    steps: int
    batch_size: int
    learning_rate: float
    log_every: int


def make_batch(pairs: Sequence[Pair], device: torch.device) -> tuple[Tensor, Tensor]:
    """Return (inputs, targets); targets are ignored in the request and the padding."""
    input_rows = []
    target_rows = []
    for pair in pairs:
        ids = encode_pair(pair.text, pair.notation)
        sep = ids.index(CHARS.index(SEPARATOR))
        inputs = ids[:-1]
        input_rows.append(torch.tensor(inputs))
        targets = ids[1:]
        targets[:sep] = [TARGET_PADDING] * sep
        target_rows.append(torch.tensor(targets))
    padded_inputs = pad_sequence(input_rows, batch_first=True, padding_value=0).to(device)
    padded_targets = pad_sequence(target_rows, batch_first=True, padding_value=TARGET_PADDING).to(device)
    return padded_inputs, padded_targets


def answer_loss(model: DiceModel, inputs: Tensor, targets: Tensor) -> Tensor:
    """Return the mean loss over the targets that are not ignored, as a tensor holding one number."""
    scores = model(inputs)
    scores = scores.flatten(0, 1)
    targets = targets.flatten()
    return cross_entropy(scores, targets)


def train(
    model: DiceModel,
    training: Sequence[Pair],
    validation: Sequence[Pair],
    config: TrainConfig,
    generator: torch.Generator,
    log: Callable[[int, float, float], None],
) -> None:
    """Train the model in place for `config.steps` batches drawn at random from `training`.

    Every `config.log_every` steps, call `log` with the step, that batch's training loss and the loss
    on one random batch from `validation`.
    """
    device = next(model.parameters()).device
    optimiser = torch.optim.AdamW(model.parameters(), config.learning_rate)

    for step in range(1, config.steps + 1):
        positions = torch.randint(len(training), (config.batch_size,), generator=generator).tolist()
        inputs, targets = make_batch([training[idx] for idx in positions], device)
        loss = answer_loss(model, inputs, targets)
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()

        if step % config.log_every == 0:
            with torch.no_grad():
                picked = [
                    validation[i]
                    for i in torch.randint(
                        len(validation), (config.batch_size,), generator=generator
                    ).tolist()
                ]
                validation_loss = answer_loss(model, *make_batch(picked, device))
            log(step, loss.item(), validation_loss.item())


def save_model(model: DiceModel, config: ModelConfig, path: Path) -> None:
    """Write the weights and the config to `path`, so the model can be rebuilt from the file alone."""
    save_data = {"model": model.state_dict(), "config": asdict(config)}
    torch.save(save_data, path)


def load_model(path: Path, device: torch.device) -> DiceModel:
    """Return the model that `save_model` wrote to `path`, rebuilt from its config, on `device`."""
    load_data = torch.load(path, device)
    config = ModelConfig(**load_data["config"])
    model = DiceModel(config=config)
    model.load_state_dict(load_data["model"])
    return model.to(device)


def _print_losses(step: int, training_loss: float, validation_loss: float) -> None:
    print(f"step {step:5d}  training {training_loss:.4f}  validation {validation_loss:.4f}")


def _build_parser() -> argparse.ArgumentParser:
    arg_parser = argparse.ArgumentParser(prog="train")
    arg_parser.add_argument("--steps", type=int, default=100, help="The number of steps to train")
    arg_parser.add_argument(
        "--data",
        type=Path,
        default="data",
        help="The path to the directory the data will be read from. Default is 'data'",
    )
    arg_parser.add_argument(
        "--out",
        type=Path,
        default="~/models/dice-dsl/model.pt",
        help="The path to the file the data will be written to. Default is '~/models/dice-dsl/model.pt'",
    )
    return arg_parser


def main(argv: Sequence[str] | None = None) -> int:
    """train [--steps N] [--data DIR] [--out FILE]"""
    parser = _build_parser()
    args = parser.parse_args(argv)
    training_path: Path = args.data / "train.jsonl"
    with training_path.open() as file:
        training = read_pairs(file)
    validation_path: Path = args.data / "validation.jsonl"
    with validation_path.open() as file:
        validation = read_pairs(file)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(device)

    torch.manual_seed(SEED)
    model_config = ModelConfig()
    model = DiceModel(model_config).to(device)
    train_config = TrainConfig(steps=args.steps, batch_size=64, learning_rate=3e-4, log_every=100)
    generator = torch.Generator().manual_seed(42)

    train(model, training, validation, train_config, generator, log=_print_losses)

    out = args.out.expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    save_model(model, model_config, out)
    print(out)
    return 0

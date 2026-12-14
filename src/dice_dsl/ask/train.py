import sys
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import click
lazy import torch
lazy from torch import Tensor
lazy from torch.nn.functional import cross_entropy
lazy from torch.nn.utils.rnn import pad_sequence

from dice_dsl.ask.chars import SEPARATOR_ID, encode_pair
from dice_dsl.corpus.dataset import Pair, read_pairs
lazy from dice_dsl.ask.model import DiceModel, ModelConfig

TARGET_PADDING = -100
SEED = 42
DEFAULT_MODEL_PATH = Path("~/models/dice-dsl/model.pt")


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
        sep = ids.index(SEPARATOR_ID)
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


def _random_batch(
    pairs: Sequence[Pair], size: int, generator: torch.Generator, device: torch.device
) -> tuple[Tensor, Tensor]:
    """Return a batch of `size` pairs drawn at random from `pairs`; a pair can be drawn twice."""
    positions = torch.randint(len(pairs), (size,), generator=generator).tolist()
    return make_batch([pairs[position] for position in positions], device)


def train(
    model: DiceModel,
    training: Sequence[Pair],
    validation: Sequence[Pair],
    config: TrainConfig,
    generator: torch.Generator,
    log: Callable[[int, float, float], None],
) -> None:
    """Train the model in place for `config.steps` batches drawn at random from `training`.

    Every `config.log_every` steps, and after the last step, call `log` with the step, that batch's
    training loss and the loss on one random batch from `validation`.
    """
    device = next(model.parameters()).device
    optimiser = torch.optim.AdamW(model.parameters(), config.learning_rate)

    for step in range(1, config.steps + 1):
        inputs, targets = _random_batch(training, config.batch_size, generator, device)
        loss = answer_loss(model, inputs, targets)
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()

        if step % config.log_every == 0 or step == config.steps:
            with torch.no_grad():
                batch = _random_batch(validation, config.batch_size, generator, device)
                validation_loss = answer_loss(model, *batch)
            log(step, loss.item(), validation_loss.item())


def save_model(model: DiceModel, path: Path) -> None:
    """Write the weights and the config to `path`, so the model can be rebuilt from the file alone."""
    save_data = {"model": model.state_dict(), "config": asdict(model.config)}
    torch.save(save_data, path)


def load_model(path: Path, device: torch.device) -> DiceModel:
    """Return the model that `save_model` wrote to `path`, rebuilt from its config, on `device`."""
    load_data = torch.load(path, device)
    config = ModelConfig(**load_data["config"])
    model = DiceModel(config=config)
    model.load_state_dict(load_data["model"])
    return model.to(device)


def pick_device() -> torch.device:
    """Return the GPU when one is found, otherwise the CPU, and say which on standard error."""
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(device, file=sys.stderr)
    return device


def _print_losses(step: int, training_loss: float, validation_loss: float) -> None:
    print(f"step {step:5d}  training {training_loss:.4f}  validation {validation_loss:.4f}")


@click.command("train")
@click.option("--steps", type=int, default=3000, show_default=True, help="The number of steps to train.")
@click.option(
    "--data",
    type=click.Path(path_type=Path),
    default=Path("data"),
    show_default=True,
    help="The path to the directory the data will be read from.",
)
@click.option(
    "--out",
    type=click.Path(path_type=Path),
    default=DEFAULT_MODEL_PATH,
    show_default=True,
    help="The path to the file the model will be written to.",
)
def train_command(steps: int, data: Path, out: Path) -> None:
    """Train the model on the generated pairs and save it."""
    training_path: Path = data / "train.jsonl"
    with training_path.open() as file:
        training = read_pairs(file)
    validation_path: Path = data / "validation.jsonl"
    with validation_path.open() as file:
        validation = read_pairs(file)
    device = pick_device()

    torch.manual_seed(SEED)
    model = DiceModel(ModelConfig()).to(device)
    train_config = TrainConfig(steps=steps, batch_size=64, learning_rate=3e-4, log_every=100)
    generator = torch.Generator().manual_seed(SEED)

    train(model, training, validation, train_config, generator, log=_print_losses)

    out = out.expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    save_model(model, out)
    print(out)

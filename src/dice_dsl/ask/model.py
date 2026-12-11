from dataclasses import dataclass

import torch
from torch import Tensor, nn

from dice_dsl.ask.chars import CHARS


@dataclass(frozen=True)
class ModelConfig:
    vocab_size: int = len(CHARS)
    context: int = 128
    width: int = 192
    layers: int = 4
    heads: int = 4


class Block(nn.Module):
    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        self.heads = config.heads
        self.attention_norm = nn.LayerNorm(config.width)
        self.query = nn.Linear(config.width, config.width)
        self.key = nn.Linear(config.width, config.width)
        self.value = nn.Linear(config.width, config.width)
        mask = torch.tril(torch.ones(config.context, config.context, dtype=torch.bool))
        self.register_buffer("mask", mask)
        self.merge = nn.Linear(config.width, config.width)
        self.mlp_norm = nn.LayerNorm(config.width)
        self.widen = nn.Linear(config.width, config.width * 4)
        self.gelu = nn.GELU()
        self.narrow = nn.Linear(config.width * 4, config.width)

    def forward(self, x: Tensor) -> Tensor:
        time = x.shape[1]
        normed = self.attention_norm(x)
        q = self.query(normed)
        k = self.key(normed)
        v = self.value(normed)
        q = self._split_heads(q)
        k = self._split_heads(k)
        v = self._split_heads(v)
        # Written by hand to see the causal mask work. The built-in
        # `F.scaled_dot_product_attention(q, k, v, is_causal=True)` gives the same numbers as these six lines.
        scores = q @ k.transpose(-2, -1)
        scores = scores / q.shape[-1] ** 0.5
        allowed = self.mask[:time, :time]
        scores = scores.masked_fill(~allowed, float("-inf"))
        weights = nn.functional.softmax(scores, dim=-1)
        mixed = weights @ v
        mixed = mixed.transpose(1, 2)
        mixed = mixed.reshape(x.shape)
        x = x + self.merge(mixed)
        y = self.narrow(self.gelu(self.widen(self.mlp_norm(x))))
        return x + y

    def _split_heads(self, tensor: Tensor) -> Tensor:
        batch, time, width = tensor.shape
        pieces = tensor.view(batch, time, self.heads, width // self.heads)
        return pieces.transpose(1, 2)


class DiceModel(nn.Module):
    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        self.config = config
        self.char_table = nn.Embedding(config.vocab_size, config.width)
        self.position_table = nn.Embedding(config.context, config.width)
        self.output = nn.Linear(config.width, config.vocab_size)
        self.blocks = nn.ModuleList(Block(config) for _ in range(config.layers))

    def forward(self, ids: Tensor) -> Tensor:
        time = ids.shape[1]
        positions = torch.arange(time, device=ids.device)
        chars = self.char_table(ids)
        vectors = self.position_table(positions)
        x = chars + vectors
        for block in self.blocks:
            x = block(x)
        return self.output(x)


def parameter_count(model: nn.Module) -> int:
    return sum(tensor.numel() for tensor in model.parameters())

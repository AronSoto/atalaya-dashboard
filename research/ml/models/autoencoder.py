"""Autoencoder (PyTorch) para detección de anomalías ATO no supervisada (Fase F2).

Se entrena SOLO con eventos legítimos; el error de reconstrucción es el score de riesgo.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import torch
from torch import nn

from research.ml.metrics import curves, evaluate


class AutoEncoder(nn.Module):
    def __init__(self, n_features: int, hidden: int = 24, latent: int = 6) -> None:
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(n_features, hidden),
            nn.ReLU(),
            nn.Linear(hidden, latent),
            nn.ReLU(),
        )
        self.decoder = nn.Sequential(
            nn.Linear(latent, hidden),
            nn.ReLU(),
            nn.Linear(hidden, n_features),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.decoder(self.encoder(x))


def train_autoencoder(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    *,
    epochs: int = 40,
    lr: float = 1e-3,
    batch_size: int = 256,
    seed: int = 42,
) -> AutoEncoder:
    """Entrena el AE solo con la clase legítima (y == 0), con SGD por minibatches."""
    torch.manual_seed(seed)
    normal = x_train[y_train.to_numpy() == 0].to_numpy(dtype="float32")
    data = torch.from_numpy(normal)
    n = data.shape[0]

    model = AutoEncoder(n_features=data.shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.MSELoss()

    model.train()
    for _ in range(epochs):
        perm = torch.randperm(n)
        for i in range(0, n, batch_size):
            batch = data[perm[i : i + batch_size]]
            opt.zero_grad()
            loss = loss_fn(model(batch), batch)
            loss.backward()
            opt.step()
    return model


def anomaly_scores(model: AutoEncoder, x: pd.DataFrame) -> np.ndarray:
    """Error de reconstrucción por fila (mayor = más anómalo)."""
    model.eval()
    with torch.no_grad():
        t = torch.from_numpy(x.to_numpy(dtype="float32"))
        err = ((model(t) - t) ** 2).mean(dim=1).numpy()
    return err


def evaluate_autoencoder(
    model: AutoEncoder, x_test: pd.DataFrame, y_test: pd.Series, *, with_curves: bool = False
) -> dict[str, Any]:
    scores = anomaly_scores(model, x_test)
    span = float(scores.max() - scores.min())
    norm = (scores - scores.min()) / span if span > 0 else scores * 0.0
    out: dict[str, Any] = dict(evaluate(y_test, norm))
    if with_curves:
        out.update(curves(y_test, norm))
    return out

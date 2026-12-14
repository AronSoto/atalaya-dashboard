"""LSTM (PyTorch) para detección secuencial de ATO (Fase F2).

Construye secuencias por usuario (ventana deslizante con padding al frente) y clasifica
el último evento de cada ventana.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import torch
from torch import nn

from research.ml.metrics import curves, evaluate


def build_sequences(
    feats: pd.DataFrame, feature_cols: list[str], label_col: str, seq_len: int = 10
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Secuencias por usuario. Devuelve X (N, seq_len, F), y (N,) y pos (N,).

    ``pos`` es la posición en ``feats`` del evento que se clasifica (el último de la
    ventana). Como el agrupado por usuario rompe el orden temporal, es lo que permite
    después aplicar el mismo corte temporal que usan los demás baselines. La ventana
    solo mira hacia atrás, así que nunca incluye eventos posteriores al clasificado.
    """
    seqs: list[np.ndarray] = []
    labels: list[int] = []
    positions: list[int] = []
    n_feat = len(feature_cols)
    ordered = feats.sort_values(["user_id", "login_timestamp"])

    for _, g in ordered.groupby("user_id", sort=False):
        arr = g[feature_cols].to_numpy(dtype="float32")
        lab = g[label_col].to_numpy()
        idx = g.index.to_numpy()
        for i in range(len(g)):
            window = arr[max(0, i - seq_len + 1) : i + 1]
            if len(window) < seq_len:
                pad = np.zeros((seq_len - len(window), n_feat), dtype="float32")
                window = np.vstack([pad, window])
            seqs.append(window)
            labels.append(int(lab[i]))
            positions.append(int(idx[i]))

    return np.stack(seqs), np.asarray(labels), np.asarray(positions)


class LSTMClassifier(nn.Module):
    def __init__(self, n_features: int, hidden: int = 48, dropout: float = 0.1) -> None:
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, batch_first=True)
        self.drop = nn.Dropout(dropout)
        self.head = nn.Linear(hidden, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        _, (h_n, _) = self.lstm(x)
        return self.head(self.drop(h_n[-1])).squeeze(-1)


def train_lstm(
    x_seq: np.ndarray,
    y: np.ndarray,
    *,
    epochs: int = 20,
    lr: float = 1e-3,
    batch_size: int = 512,
    seed: int = 42,
) -> LSTMClassifier:
    """Entrena el LSTM con SGD por minibatches (mejor generalización que full-batch)."""
    torch.manual_seed(seed)
    model = LSTMClassifier(n_features=x_seq.shape[2])
    opt = torch.optim.Adam(model.parameters(), lr=lr)

    pos = float(y.sum())
    neg = float(len(y) - pos)
    pos_weight = torch.tensor([neg / pos if pos > 0 else 1.0])
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=pos_weight)

    xt = torch.from_numpy(x_seq)
    yt = torch.from_numpy(y.astype("float32"))
    n = len(yt)

    model.train()
    for _ in range(epochs):
        perm = torch.randperm(n)
        for i in range(0, n, batch_size):
            idx = perm[i : i + batch_size]
            opt.zero_grad()
            loss = loss_fn(model(xt[idx]), yt[idx])
            loss.backward()
            opt.step()
    return model


def evaluate_lstm(
    model: LSTMClassifier, x_seq: np.ndarray, y: np.ndarray, *, with_curves: bool = False
) -> dict[str, Any]:
    model.eval()
    with torch.no_grad():
        scores = torch.sigmoid(model(torch.from_numpy(x_seq))).numpy()
    out: dict[str, Any] = dict(evaluate(y, scores))
    if with_curves:
        out.update(curves(y, scores))
    return out

"""Train the knowledge tracing model on your answer history:

python -m engine.cli.train [--epochs 50] [--hidden 64]. The model is only used once it has
enough data and passes its check. Until then FSRS decides.
"""
from __future__ import annotations

import argparse
import math

import engine.subjects  # noqa: F401  (ensures all concepts exist for the index)
from engine.db.seed import load_all


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the global DKT model.")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--hidden", type=int, default=64)
    parser.add_argument(
        "--pretrain", action="store_true",
        help="cold-start: train on synthetic data and mark the checkpoint pretrained",
    )
    args = parser.parse_args()

    load_all()
    from engine.tracing import infer

    if args.pretrain:
        from engine.tracing.pretrain import pretrain
        result = pretrain(n_epochs=args.epochs, hidden=args.hidden)
    else:
        from engine.tracing.train import train
        result = train(n_epochs=args.epochs, hidden=args.hidden)
    if result.get("error"):
        print(f"Not enough data yet: {result['error']}")
    else:
        auc = result.get("val_auc")
        auc_str = "n/a" if auc is None or math.isnan(auc) else f"{auc:.3f}"
        print(
            f"Trained on {result['n_interactions']} interactions, "
            f"{result['epochs_run']} epochs. Best val-AUC = {auc_str}."
        )
    print(f"DKT active: {infer.dkt_is_active()}")


if __name__ == "__main__":
    main()

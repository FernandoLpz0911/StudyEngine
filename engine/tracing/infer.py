"""Load the best checkpoint and predict P(correct) for each concept."""
from __future__ import annotations

from pathlib import Path

# torch is optional. Without it FSRS chooses what comes next.
try:
    import torch

    from engine.tracing.concept_index import load as load_index
    from engine.tracing.dataset import Step, encode_history
    from engine.tracing.model import DKT

    _TORCH_OK = True
except ImportError:
    _TORCH_OK = False

_BEST_CHECKPOINT = Path(__file__).parent / "checkpoints" / "dkt_best.pt"


def _load_model(device: torch.device) -> tuple[DKT, dict[str, int]] | None:
    if not _BEST_CHECKPOINT.exists():
        return None
    ckpt = torch.load(_BEST_CHECKPOINT, map_location=device, weights_only=True)
    concept_index = load_index()
    if not _knows_these_concepts(ckpt, concept_index):
        return None
    model = DKT(
        n_concepts=ckpt["n_concepts"],
        hidden=ckpt["hidden"],
        layers=ckpt["layers"],
        dropout=ckpt.get("dropout", 0.2),
        n_features=ckpt.get("n_features", 0),
    ).to(device)
    model.load_state_dict(ckpt["model_state"])
    model.eval()
    return model, concept_index


def _knows_these_concepts(ckpt: dict, concept_index: dict[str, int]) -> bool:
    """Each output of the network belongs to one concept, so the list has to be the same one."""
    return ckpt.get("concepts") == list(concept_index)


def predict(
    history: list[tuple[str, bool, float]],
    device_str: str = "auto",
) -> dict[str, float] | None:
    """Predict {concept_id:

    P(correct)} for all concepts from a (concept_id, is_correct, time_days) history.
    """
    if not _TORCH_OK or not history:
        return None

    if device_str == "auto":
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        device = torch.device(device_str)

    result = _load_model(device)
    if result is None:
        return None

    model, concept_index = result
    M = len(concept_index)

    indexed: list[Step] = [
        (concept_index[cid], int(correct), t)
        for cid, correct, t in history
        if cid in concept_index
    ]
    if not indexed:
        return None

    x = encode_history(indexed, M).unsqueeze(0)
    with torch.no_grad():
        preds = model(x.to(device))   # (1, T, M)

    last = preds[0, -1, :].cpu()     # (M,); newest timestep holds current mastery

    idx_to_cid = {v: k for k, v in concept_index.items()}
    return {idx_to_cid[i]: float(last[i]) for i in range(M)}


def dkt_is_active() -> bool:
    """True when a checkpoint exists and is good enough to use."""
    from engine.config import DKT_MIN_AUC, DKT_MIN_INTERACTIONS
    from engine.db.dao import count_answered_interactions

    meta = checkpoint_meta()
    if meta is None:
        return False
    auc = meta.get("val_auc")
    if auc is None or auc < DKT_MIN_AUC or not meta["fits"]:
        return False
    if meta.get("pretrained"):
        return True
    return count_answered_interactions() >= DKT_MIN_INTERACTIONS


def checkpoint_meta() -> dict | None:
    """Return metadata from the best checkpoint, or None if unavailable."""
    if not _TORCH_OK or not _BEST_CHECKPOINT.exists():
        return None
    ckpt = torch.load(_BEST_CHECKPOINT, map_location="cpu", weights_only=True)
    return {
        "epoch": ckpt.get("epoch"),
        "val_auc": ckpt.get("val_auc"),
        "n_concepts": ckpt.get("n_concepts"),
        "pretrained": ckpt.get("pretrained", False),
        "fits": _knows_these_concepts(ckpt, load_index()),
    }

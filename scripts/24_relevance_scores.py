"""Score exam 1: how well each decision model tells relevant documents from irrelevant ones.

Relevant = one of the question's expected documents (the benchmark's answer key). For each model,
on the pairs every compared model answered:
- AUC: the chance a relevant document gets a higher probability than an irrelevant one. No
  threshold involved. 95% interval by resampling questions, since the pairs of one question are
  not independent.
- At 0.5, the threshold nobody chose: share of relevant documents said yes (TPR), share of
  irrelevant ones said no (TNR), and how many of a question's top 10 get a yes.
- A threshold chosen on dev only (highest TPR + TNR), then applied unchanged on test.
- Calibration: ten bins of probability; in each, the share of documents really relevant. ECE is
  the average gap between what the model says and what happens, weighted by bin size.
"""

import argparse
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from enterprise_rag.decision import MODELS

RESULTS = Path("evals/results")
EDGES = np.linspace(0, 1, 11)

parser = argparse.ArgumentParser()
parser.add_argument("--models", nargs="+", default=list(MODELS), choices=MODELS)
parser.add_argument("--resamples", type=int, default=1000)
args = parser.parse_args()
cols = [f"p_{m}" for m in args.models]


def auc(y: np.ndarray, p: np.ndarray) -> float:
    """Mann-Whitney: ranks of the relevant documents among all; ties count half."""
    ranks = pd.Series(p).rank().to_numpy()
    n1 = y.sum()
    n0 = len(y) - n1
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def rates(y: np.ndarray, p: np.ndarray, t: float) -> tuple[float, float]:
    """TPR: relevant documents said yes. TNR: irrelevant documents said no."""
    return float((p[y] >= t).mean()), float((p[~y] < t).mean())


def best_threshold(y: np.ndarray, p: np.ndarray) -> float:
    """The threshold with the highest TPR + TNR; ties go to the one closest to 0.5."""
    candidates = np.unique(p)
    yes = p[None, :] >= candidates[:, None]
    score = yes[:, y].mean(axis=1) - yes[:, ~y].mean(axis=1)  # TPR + TNR - 1
    best = np.flatnonzero(score == score.max())
    return float(candidates[best[np.argmin(abs(candidates[best] - 0.5))]])


def calibration(y: np.ndarray, p: np.ndarray) -> tuple[pd.DataFrame, float]:
    bins = np.clip(np.digitize(p, EDGES[1:-1]), 0, 9)
    rows = []
    for b in range(10):
        inside = bins == b
        if inside.any():
            rows.append(
                (b, EDGES[b], EDGES[b + 1], inside.sum(), p[inside].mean(), y[inside].mean())
            )
    table = pd.DataFrame(rows, columns=["bin", "low", "high", "pairs", "mean_p", "share_relevant"])
    ece = float((table.pairs * (table.share_relevant - table.mean_p).abs()).sum() / len(p))
    return table, ece


def resampled_aucs(df: pd.DataFrame, n: int, seed: int = 42) -> dict[str, np.ndarray]:
    """AUC of each model on n resamples of the questions; the same resamples for every model."""
    rng = np.random.default_rng(seed)
    groups = [g for _, g in df.groupby("question_id")]
    y = [g.relevant.to_numpy(bool) for g in groups]
    p = {c: [g[c].to_numpy() for g in groups] for c in cols}
    out = {c: [] for c in cols}
    for _ in range(n):
        pick = rng.integers(0, len(groups), len(groups))
        yy = np.concatenate([y[i] for i in pick])
        for c in cols:
            out[c].append(auc(yy, np.concatenate([p[c][i] for i in pick])))
    return {c: np.array(v) for c, v in out.items()}


frames = {}
for split in ("dev", "test"):
    path = RESULTS / f"g1_relevance_exam_{split}_pairs.csv"
    if not path.exists():
        print(f"{split}: no pairs file yet")
        continue
    df = pd.read_csv(path)
    complete = df.dropna(subset=cols)
    print(f"{split}: {len(complete)} of {len(df)} pairs answered by {', '.join(args.models)}")
    if complete.empty:
        continue
    frames[split] = complete
    print(f"{split}: {len(complete)} of {len(df)} pairs answered by {', '.join(args.models)}")
    frames[split] = complete
if "dev" not in frames:
    raise SystemExit("Run the dev split first: thresholds are chosen on dev.")

dev = frames["dev"]
thresholds = {c: best_threshold(dev.relevant.to_numpy(bool), dev[c].to_numpy()) for c in cols}

scores, calib = [], []
for split, df in frames.items():
    y = df.relevant.to_numpy(bool)
    top = df["rank"].to_numpy() > 0
    samples = resampled_aucs(df, args.resamples)
    for c in cols:
        p = df[c].to_numpy()
        tpr_half, tnr_half = rates(y, p, 0.5)
        tpr_dev, tnr_dev = rates(y, p, thresholds[c])
        table, ece = calibration(y, p)
        calib.append(table.assign(split=split, model=c[2:]))
        yes_in_top = pd.Series(p[top] >= 0.5).groupby(df.question_id.to_numpy()[top]).sum()
        scores.append(
            {
                "split": split,
                "model": c[2:],
                "pairs": len(df),
                "relevant": int(y.sum()),
                "auc": auc(y, p),
                "auc_low": np.percentile(samples[c], 2.5),
                "auc_high": np.percentile(samples[c], 97.5),
                "tpr_at_0.5": tpr_half,
                "tnr_at_0.5": tnr_half,
                "yes_in_top10_at_0.5": yes_in_top.mean(),
                "dev_threshold": thresholds[c],
                "tpr_at_dev_threshold": tpr_dev,
                "tnr_at_dev_threshold": tnr_dev,
                "ece": ece,
                "median_p_relevant": np.median(p[y]),
                "median_p_irrelevant": np.median(p[~y]),
            }
        )
    for a, b in combinations(cols, 2):
        gap = auc(y, df[a].to_numpy()) - auc(y, df[b].to_numpy())
        low, high = np.percentile(samples[a] - samples[b], [2.5, 97.5])
        print(f"{split}: AUC {a[2:]} - {b[2:]} = {gap:+.3f} (95%: {low:+.3f} to {high:+.3f})")

scores = pd.DataFrame(scores)
scores.to_csv(RESULTS / "g1_relevance_exam_scores.csv", index=False)
pd.concat(calib).to_csv(RESULTS / "g1_relevance_exam_calibration.csv", index=False)
print(scores.set_index(["split", "model"]).round(3).T.to_string())

"""Cong cu AUC dung chung cho mo phong va kiem chung so that.

auc(x, y)            : AUC = P(X+ > X-) + 1/2 P(X+ = X-), tinh bang hang (xu ly hoa).
auc_strat(x, y, z, k): AUC phan tang theo k nhom phan vi cua z, gop trong so n+ * n-.
"""
import numpy as np
from scipy.stats import rankdata


def auc(x, y):
    x = np.asarray(x, float); y = np.asarray(y, int)
    n1 = int(y.sum()); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(x)  # hang trung binh cho gia tri bang nhau
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)


def auc_strat(x, y, z, k=5):
    x = np.asarray(x, float); y = np.asarray(y, int); z = np.asarray(z, float)
    cuts = np.quantile(z, np.linspace(0, 1, k + 1)[1:-1])
    g = np.searchsorted(cuts, z, side="right")
    num = den = 0.0
    for j in range(k):
        m = g == j
        n1 = int(y[m].sum()); n0 = int(m.sum()) - n1
        if n1 and n0:
            num += auc(x[m], y[m]) * n1 * n0; den += n1 * n0
    return num / den if den else np.nan


def cluster_boot(fn, clusters, B=300, seed=0):
    """Bootstrap theo cum: fn(index_array) -> so; tra ve (p5, p95)."""
    rng = np.random.default_rng(seed)
    clusters = np.asarray(clusters)
    uniq = np.unique(clusters)
    idx = {c: np.flatnonzero(clusters == c) for c in uniq}
    out = []
    for _ in range(B):
        pick = rng.choice(uniq, size=len(uniq), replace=True)
        ii = np.concatenate([idx[c] for c in pick])
        v = fn(ii)
        if np.isfinite(v):
            out.append(v)
    return (float(np.quantile(out, .05)), float(np.quantile(out, .95))) if len(out) > 20 else (np.nan, np.nan)

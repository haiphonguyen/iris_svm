"""Optimization experiments on the model side (evaluation only; the training script is not replaced).

A. Regularization C in {0.1, 1, 10, 100}: accuracy on the project split, 5-fold CV on the training
   rows, and 100 random stratified 120/30 splits (to see whether a difference is real or luck).
B. Feature subset: the two petal features only (6 multiplications instead of 12).
C. Power-of-two scaling of all coefficients before quantization (argmax is unchanged by a positive
   scale, so the free range of Q4.x is used for precision) at small word lengths.
D. Difference form: d0 = s0 - s2, d1 = s1 - s2 with coefficients subtracted after quantization
   (8 products instead of 12); class = 0 if d0 >= d1 and d0 >= 0, else 1 if d1 >= 0, else 2.
   Checked bit for bit against the 3-score argmax on the data set and on random vectors.

Run with the week2 environment from the project root:
  reference\\week2\\.venv\\Scripts\\python.exe -I model\\optimized\\opt_ai_experiments.py
Output: results/model/optimized/opt_ai.json
"""
import csv
import json
import math
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from sklearn.model_selection import StratifiedKFold, StratifiedShuffleSplit, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in model/optimized/)
REF = ROOT / "reference" / "iris_svm_de2i_150_last_run"
ML = json.loads((ROOT / "results" / "model" / "standard" / "ml_report_data.json").read_text())
X = np.array(ML["features"])
Y = np.array(ML["labels"])
TEST = np.array(ML["test_idx"])
TRAIN = np.array([i for i in range(150) if i not in set(ML["test_idx"])])


def q(v, f, w):
    r = math.floor(v * (1 << f) + 0.5)
    return max(-(1 << (w - 1)), min((1 << (w - 1)) - 1, r))


def argmax_low(s):
    best = 0
    for k in range(1, len(s)):
        if s[k] > s[best]:
            best = k
    return best


def svc(C):
    return LinearSVC(C=C, dual="auto", max_iter=10000, random_state=42)


def fit_folded(C, cols, idx):
    sc = StandardScaler().fit(X[idx][:, cols])
    m = svc(C).fit(sc.transform(X[idx][:, cols]), Y[idx])
    W = m.coef_ / sc.scale_
    b = m.intercept_ - (m.coef_ * sc.mean_ / sc.scale_).sum(1)
    return W, b


def int_eval(W, b, cols, width, scale_k=0):
    frac = width - 4
    acc = 2 * width + 4
    Wq = [[q(w * 2 ** scale_k, frac, width) for w in row] for row in W]
    Bq = [q(v * 2 ** scale_k, 2 * frac, acc) for v in b]
    sat = any(abs(w * 2 ** scale_k) >= 8 for row in W for w in row)
    pred = []
    for x in X[:, cols]:
        xq = [q(v, frac, width) for v in x]
        pred.append(argmax_low([sum(a * c for a, c in zip(xq, Wq[k])) + Bq[k] for k in range(3)]))
    pred = np.array(pred)
    return dict(all=int((pred == Y).sum()), test=int((pred[TEST] == Y[TEST]).sum()), w_saturated=sat), pred


def main():
    out = {}
    cols4, cols2 = [0, 1, 2, 3], [2, 3]
    # A + B: model choice
    rows = []
    sss = StratifiedShuffleSplit(n_splits=100, test_size=30, random_state=7)
    for cols, tag in ((cols4, "4 features"), (cols2, "petal only")):
        for C in (0.1, 1.0, 10.0, 100.0):
            W, b = fit_folded(C, cols, TRAIN)
            fl = np.array([argmax_low(list(W @ x + b)) for x in X[:, cols]])
            cv = cross_val_score(make_pipeline(StandardScaler(), svc(C)), X[TRAIN][:, cols], Y[TRAIN],
                                 cv=StratifiedKFold(5, shuffle=True, random_state=42))
            rep = []
            for tr, te in sss.split(X, Y):
                Wr, br = fit_folded(C, cols, tr)
                p = np.array([argmax_low(list(Wr @ x + br)) for x in X[te][:, cols]])
                rep.append((p == Y[te]).mean())
            r = dict(features=tag, C=C, test=int((fl[TEST] == Y[TEST]).sum()), all=int((fl == Y).sum()),
                     cv_mean=float(cv.mean()), cv_std=float(cv.std()), rep_mean=float(np.mean(rep)),
                     rep_std=float(np.std(rep)), rep_p5=float(np.percentile(rep, 5)), max_abs_w=float(np.abs(W).max()),
                     max_abs_b=float(np.abs(b).max()))
            for wdt in (8, 12, 16):
                r["q%d" % wdt] = int_eval(W, b, cols, wdt)[0]
            rows.append(r)
            print("%-10s C=%-5s test %2d/30 all %3d/150 | CV %.3f+-%.3f | 100 splits %.3f+-%.3f (p5 %.3f) | max|w| %.2f |b| %.2f | Q4.4 %s Q4.12 %s"
                  % (tag, C, r["test"], r["all"], r["cv_mean"], r["cv_std"], r["rep_mean"], r["rep_std"], r["rep_p5"],
                     r["max_abs_w"], r["max_abs_b"], r["q8"], r["q16"]), flush=True)
    out["model"] = rows

    # C: power-of-two scaling of the current model (C = 1, 4 features)
    W, b = np.array(ML["coef_folded"]["W"]), np.array(ML["coef_folded"]["b"])
    fl = np.array([argmax_low(list(W @ x + b)) for x in X])
    sc_rows = []
    for wdt in (4, 5, 6, 7, 8):
        for k in (0, 1, 2):
            r, pred = int_eval(W, b, cols4, wdt, k)
            r.update(width=wdt, k=k, changed=int((pred != fl).sum()))
            sc_rows.append(r)
            print("scale 2^%d  W=%d: all %3d/150 test %2d/30 changed %2d %s" % (k, wdt, r["all"], r["test"], r["changed"],
                  "(weights saturate)" if r["w_saturated"] else ""))
    out["scaling"] = sc_rows

    # D: difference form, bit-exact check against the 3-score argmax (Q4.12 coefficients of the RTL)
    width, frac, accw = 16, 12, 36
    Wq = [[q(w, frac, width) for w in row] for row in W]
    Bq = [q(v, 2 * frac, accw) for v in b]
    Dw = [[Wq[0][i] - Wq[2][i] for i in range(4)], [Wq[1][i] - Wq[2][i] for i in range(4)]]
    Db = [Bq[0] - Bq[2], Bq[1] - Bq[2]]
    rnd = random.Random(1)
    vecs = [[q(v, frac, width) for v in x] for x in X]
    vecs += [[rnd.randint(-32768, 32767) for _ in range(4)] for _ in range(100000)]
    vecs += [[v] * 4 for v in (0, 1, -1, 32767, -32768)]
    mism = 0
    ties = 0
    for xq in vecs:
        s = [sum(a * c for a, c in zip(xq, Wq[k])) + Bq[k] for k in range(3)]
        d = [sum(a * c for a, c in zip(xq, Dw[k])) + Db[k] for k in range(2)]
        cd = 0 if (d[0] >= d[1] and d[0] >= 0) else (1 if d[1] >= 0 else 2)
        mism += cd != argmax_low(s)
        ties += len(set(s)) < 3
    dw_max = max(abs(v) for row in Dw for v in row)
    out["difference"] = dict(vectors=len(vecs), mismatches=mism, ties_in_vectors=ties, diff_weight_max=dw_max,
                             diff_weight_bits=dw_max.bit_length() + 1, weight_bits=width,
                             diff_bias_bits=max(abs(v) for v in Db).bit_length() + 1)
    print("difference form:", out["difference"])
    (ROOT / "results" / "model" / "optimized").mkdir(parents=True, exist_ok=True)
    (ROOT / "results" / "model" / "optimized" / "opt_ai.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

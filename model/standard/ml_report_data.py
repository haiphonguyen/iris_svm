"""Numbers for the machine-learning chapter of the report (data, training, quantization, margins).

Re-trains the model exactly as the coefficients were produced (StandardScaler on the training
rows, LinearSVC one-vs-rest, C = 1), folds the scaler into the weights and evaluates the floating-
point model and the three fixed-point formats. The quantized coefficients are checked against
the headers the RTL uses (rtl/generated/standard/<fmt>/coef_data.vh); the script stops if any differs.
Also runs a 5-fold cross-validation of C on the training set as a sensitivity check.

Needs scikit-learn: run with the week2 environment, from the project root:
  reference\\week2\\.venv\\Scripts\\python.exe -I model\\standard\\ml_report_data.py
Writes results/model/standard/ml_report_data.json (read by report/project_report/build_report.py and report/project_report/make_report_figures.py).
Reads reference/ only; writes nothing there.
"""
import csv
import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
import sklearn
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[2]   # project root (this file is in model/standard/)
REF = ROOT / "reference" / "iris_svm_de2i_150_last_run"
FORMATS = {"q4_4": (8, 4, 20), "q4_8": (12, 8, 28), "q4_12": (16, 12, 36)}
FEATS = ("sepal_length", "sepal_width", "petal_length", "petal_width")
NAMES = ["setosa", "versicolor", "virginica"]


def q(v, f, w):
    r = math.floor(v * (1 << f) + 0.5)                     # round half up, then saturate
    return max(-(1 << (w - 1)), min((1 << (w - 1)) - 1, r))


def to_signed(v, w):
    v &= (1 << w) - 1
    return v - (1 << w) if v >> (w - 1) else v


def rtl_coefs(fmt):
    t = (ROOT / "rtl" / "generated" / "standard" / fmt / "coef_data.vh").read_text()
    vals = {}
    for width, name, hx in re.findall(r"localparam signed \[(\d+):0\]\s+(\w+)\s*=\s*\d+'sh([0-9a-fA-F]+)", t):
        vals[name] = to_signed(int(hx, 16), int(width) + 1)
    return vals


def argmax_low(s):
    best = 0
    for k in (1, 2):
        if s[k] > s[best]:
            best = k
    return best


def cm(y, p):
    m = [[0] * 3 for _ in range(3)]
    for a, b in zip(y, p):
        m[int(a)][int(b)] += 1
    return m


def prf(y, p):
    pr, rc, f1, sup = precision_recall_fscore_support(y, p, labels=[0, 1, 2], zero_division=0)
    return [dict(cls=NAMES[k], precision=float(pr[k]), recall=float(rc[k]), f1=float(f1[k]), support=int(sup[k]))
            for k in range(3)]


def main():
    rows = list(csv.DictReader(open(REF / "data" / "iris.csv")))
    X = np.array([[float(r[k]) for k in FEATS] for r in rows])
    y = np.array([int(r["label"]) for r in rows])
    split = json.loads((REF / "data" / "split_indices.json").read_text())
    tr, te = np.array(split["train_indices"]), np.array(split["test_indices"])

    out = dict(versions=dict(python=sys.version.split()[0], sklearn=sklearn.__version__, numpy=np.__version__),
               n=len(y), n_train=len(tr), n_test=len(te), test_idx=te.tolist(),
               per_class_train=np.bincount(y[tr]).tolist(), per_class_test=np.bincount(y[te]).tolist())
    stats = []
    for i, f in enumerate(FEATS):
        st = dict(feature=f, min=float(X[:, i].min()), max=float(X[:, i].max()), cls=[])
        for k in range(3):
            v = X[y == k, i]
            st["cls"].append(dict(mean=float(v.mean()), std=float(v.std(ddof=1)), min=float(v.min()), max=float(v.max())))
        stats.append(st)
    out["feature_stats"] = stats
    out["features"] = X.tolist()
    out["labels"] = y.tolist()

    # training exactly as the coefficients were produced
    cfg = dict(C=1.0, dual="auto", max_iter=10000, random_state=42)
    sc = StandardScaler().fit(X[tr])
    clf = LinearSVC(**cfg).fit(sc.transform(X[tr]), y[tr])
    Wf = clf.coef_ / sc.scale_
    bf = clf.intercept_ - (clf.coef_ * sc.mean_ / sc.scale_).sum(axis=1)
    out["train_config"] = dict(cfg, multi_class="ovr", loss="squared_hinge", penalty="l2",
                               n_iter=int(np.max(clf.n_iter_)))
    out["scaler"] = dict(mean=sc.mean_.tolist(), std=sc.scale_.tolist())
    out["coef_std"] = dict(W=clf.coef_.tolist(), b=clf.intercept_.tolist())
    out["coef_folded"] = dict(W=Wf.tolist(), b=bf.tolist())

    s_float = X @ Wf.T + bf                                  # 150 x 3 float scores
    p_float = np.array([argmax_low(s) for s in s_float])
    out["float"] = dict(test_correct=int((p_float[te] == y[te]).sum()), all_correct=int((p_float == y).sum()),
                        cm_test=cm(y[te], p_float[te]), cm_all=cm(y, p_float),
                        prf_test=prf(y[te], p_float[te]), prf_all=prf(y, p_float))
    true_margin = []
    for n in range(len(y)):
        others = [s_float[n, k] for k in range(3) if k != y[n]]
        true_margin.append(float(s_float[n, y[n]] - max(others)))
    srt = np.sort(s_float, axis=1)
    gap = srt[:, 2] - srt[:, 1]
    out["margin"] = dict(true_margin=true_margin, decision_gap_min=float(gap.min()),
                         decision_gap_argmin=int(gap.argmin()), n_gap_below_0_05=int((gap < 0.05).sum()))
    out["errors"] = [dict(idx=int(n), x=X[n].tolist(), true=int(y[n]), pred=int(p_float[n]),
                          split="test" if n in set(te.tolist()) else "train",
                          scores=s_float[n].tolist()) for n in range(len(y)) if p_float[n] != y[n]]

    out["formats"] = {}
    for fmt, (dw, fw, aw) in FORMATS.items():
        rtl = rtl_coefs(fmt)
        Wq = [[q(Wf[k, i], fw, dw) for i in range(4)] for k in range(3)]
        bq = [q(bf[k], 2 * fw, aw) for k in range(3)]
        for k in range(3):                                   # must be exactly what the RTL uses
            assert bq[k] == rtl["B%d" % k], (fmt, k)
            for i in range(4):
                assert Wq[k][i] == rtl["W%d_%d" % (k, i)], (fmt, k, i)
        xq = [[q(v, fw, dw) for v in X[n]] for n in range(len(y))]
        sq = [[sum(xq[n][i] * Wq[k][i] for i in range(4)) + bq[k] for k in range(3)] for n in range(len(y))]
        pq = np.array([argmax_low(s) for s in sq])
        err = np.abs(np.array(sq, dtype=float) / (1 << (2 * fw)) - s_float)
        werr = np.abs(np.array(Wq, dtype=float) / (1 << fw) - Wf)
        out["formats"][fmt] = dict(data_w=dw, frac_w=fw, acc_w=aw, W=Wq, b=bq,
                                   test_correct=int((pq[te] == y[te]).sum()), all_correct=int((pq == y).sum()),
                                   changed_vs_float=int((pq != p_float).sum()),
                                   max_score_err=float(err.max()), mean_score_err=float(err.mean()),
                                   max_weight_err=float(werr.max()), score_lsb=2.0 ** (-2 * fw),
                                   input_lsb=2.0 ** (-fw))

    # sensitivity of the regularization constant (training set only, 5-fold stratified)
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv = []
    for C in (0.01, 0.1, 1.0, 10.0, 100.0):
        pipe = make_pipeline(StandardScaler(), LinearSVC(C=C, dual="auto", max_iter=100000, random_state=42))
        s = cross_val_score(pipe, X[tr], y[tr], cv=skf)
        full = make_pipeline(StandardScaler(), LinearSVC(C=C, dual="auto", max_iter=100000, random_state=42))
        full.fit(X[tr], y[tr])
        cv.append(dict(C=C, cv_mean=float(s.mean()), cv_std=float(s.std()),
                       test_correct=int((full.predict(X[te]) == y[te]).sum())))
    out["cv"] = cv

    (ROOT / "results" / "model" / "standard" / "ml_report_data.json").write_text(json.dumps(out, indent=1))
    print("float: test %d/30 all %d/150" % (out["float"]["test_correct"], out["float"]["all_correct"]))
    for fmt, f in out["formats"].items():
        print("%s: test %d all %d changed %d max score err %.5f max weight err %.6f" % (
            fmt, f["test_correct"], f["all_correct"], f["changed_vs_float"], f["max_score_err"], f["max_weight_err"]))
    print("margin min gap %.4f (sample %d); errors %s" % (out["margin"]["decision_gap_min"],
          out["margin"]["decision_gap_argmin"], [(e["idx"], e["true"], e["pred"], e["split"]) for e in out["errors"]]))
    for c in cv:
        print("C=%g cv %.3f +- %.3f test %d/30" % (c["C"], c["cv_mean"], c["cv_std"], c["test_correct"]))


if __name__ == "__main__":
    main()

"""Constructive alignment of the modules (her request of 2026-12-18: ILOs and IBSE). For every module of every
experiment, checks that

  * each intended learning outcome (experiment.yml: learn) starts with an action verb that can be observed and
    assessed (not "understand", "know", "learn", "see", "be aware of": Biggs & Tang; the course base of DTU);
  * each outcome is assessed (assess: the numbers of the questions Q1, Q2... that check it, "bench" for the gestures
    of a bench, "game" for the score of a game), and each question assesses at least one outcome;
  * the module asks its question (question:) and, when it has a first guess (hypothesis:), offers 2 to 4 options and
    the results that can decide it (evidence).

    python tools/check_alignment.py            # exit code 1 if anything is missing
"""
import glob
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERBS = {"answer", "apply", "argue", "balance", "build", "choose", "combine", "compare", "compute", "convert", "correct",
         "count", "decide", "describe", "estimate", "explain", "find", "fit", "follow", "identify", "justify", "list",
         "make", "map", "measure", "plan", "predict", "read", "rebuild", "recognize", "report", "subtract", "tell",
         "test", "turn", "write"}
VAGUE = {"understand", "know", "learn", "see", "appreciate", "be"}


def check():
    bad = []
    for p in sorted(glob.glob(os.path.join(ROOT, "*", "experiments", "*", "experiment.yml"))):
        X = yaml.safe_load(open(p, encoding="utf-8"))
        if X.get("kind") == "presentation":
            continue
        for m in X["modules"]:
            where = f"{X['id']}/{m['id']}"
            learn, assess, nq = m.get("learn") or [], m.get("assess") or [], len(m.get("questions") or [])
            if not m.get("question"):
                bad.append(f"{where}: no question")
            if len(assess) != len(learn):
                bad.append(f"{where}: {len(learn)} outcomes but {len(assess)} assess entries")
            for x in learn:
                v = x.split()[0].lower().strip(",;")
                if v in VAGUE or v not in VERBS:
                    bad.append(f"{where}: outcome without an assessable verb: {x!r}")
            used = set()
            for x, a in zip(learn, assess):
                if not a:
                    bad.append(f"{where}: outcome not assessed: {x!r}")
                for k in a:
                    if k in ("bench", "game"):
                        continue
                    if not isinstance(k, int) or not 1 <= k <= nq:
                        bad.append(f"{where}: Q{k} does not exist ({nq} questions)")
                    used.add(k)
            for k in range(1, nq + 1):
                if k not in used:
                    bad.append(f"{where}: Q{k} ({m['questions'][k - 1]}) assesses no outcome")
            h = m.get("hypothesis")
            if h and not (2 <= len(h.get("options") or []) <= 4 and h.get("evidence") and h.get("prompt")):
                bad.append(f"{where}: hypothesis needs a prompt, 2-4 options and evidence")
    return bad


if __name__ == "__main__":
    bad = check()
    print("\n".join(bad) or "Every module aligned: outcomes with verbs, each assessed, each question used.")
    sys.exit(1 if bad else 0)

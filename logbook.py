"""The logbook of a page (her request of 2026-12-15; made a notebook of the method, step by step, the same day: see
book() below): the student's scientific notebook, beside the page in the drawer
of the calculator (calcpad.js, tab Logbook). It writes itself as the student works, and the student adds lines:

  * the measurements: every image or count of the proposal, read from the log of its folder (raw/log.jsonl, the
    record the instrument keeps of each action); the images of one tomography make one line;
  * the results: every question answered right (the answer given, and the explanation of the question: the method
    and its formula), or whose answer was shown (marked so);
  * the notes: the lines the student writes, kept in the state of the experiment (or beside the answers without a
    proposal).

Nothing is stored twice: measurements and results are read again from their own records each time the logbook is
drawn, so it is the same after a restart of the page, on another day, or on another computer of the class."""
import datetime
import json
import os
import re

MEASURES = {"camera": "Image", "count": "Count", "tof_image": "Image in time of flight", "polarimetry": "Polarimetry"}
_ANGLE = re.compile(r"(\s+rot=-?[\d.]+|,\s*-?[\d.]+\s*°)$")


def stamp(t=None):
    """A time as written in the logbook, 'YYYY-MM-DD HH:MM:SS' (now if None), from ISO or 'YYYY-MM-DD HH:MM:SS'."""
    if t is None:
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return str(t).replace("T", " ")[:19]


def _duration(s):
    s = float(s or 0)
    if s >= 3600:
        return f"{s / 3600:.3g} h"
    if s >= 60:
        return f"{s / 60:.3g} min"
    return f"{s:.3g} s"


def measurements(folder):
    """The measurements of a proposal folder, oldest first: [dict(kind="measure", time, title, body)]. The images of
    one tomography (the same title but for their angle, one after the other) make one line."""
    path = os.path.join(folder or "", "log.jsonl")
    rows = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                d = e.get("details") or {}
                if e.get("action") not in MEASURES or d.get("deleted") or not d.get("file"):
                    continue
                rows.append((stamp(e.get("time")), e["action"], d))
    except OSError:
        return []
    out = []
    for time, action, d in rows:
        title = str(d.get("title") or "").strip()
        base = _ANGLE.sub("", title)
        last = out[-1] if out else None
        if last and last["_base"] == base and last["_action"] == action and base:
            last["_n"] += 1
            last["_t"] += float(d.get("t") or 0)
            last["_files"].append(d["file"])
            continue
        out.append(dict(kind="measure", time=time, _base=base, _action=action, _n=1, _t=float(d.get("t") or 0),
                        _px=d.get("pixels"), _files=[d["file"]], _title=title))
    for m in out:
        what = MEASURES[m["_action"]]
        if m["_n"] > 1:
            m["title"] = f"{m['_base'] or what} ({m['_n']} images)"
            m["body"] = (f"{what}s, {_duration(m['_t'] / m['_n'])} each, {_duration(m['_t'])} of beam in all · files "
                         f"{m['_files'][0]} to {m['_files'][-1]}")
        else:
            m["title"] = m["_title"] or what
            m["body"] = f"{what}, {_duration(m['_t'])} of beam" + (f", {m['_px']} px" if m["_px"] else "") + \
                        f" · file {m['_files'][0]}"
        for k in [k for k in m if k.startswith("_")]:
            del m[k]
    return out


def _v(x):
    """A value of a question that may be computed when asked (quiz.Quiz.number with a value that is a function)."""
    try:
        return x() if callable(x) else x
    except Exception:                      # noqa: BLE001 (e.g. what it depends on is not chosen any more)
        return ""


def results(quizzes, md):
    """The questions answered right (or whose answer was shown) in these quizzes: [dict(kind="result", ...)]."""
    out = []
    for q in quizzes:
        for it in q.items:
            lg = it.get("log")
            if not lg or it["state"] not in ("right", "revealed"):
                continue
            if it["state"] == "right":
                given = lg["fmt"](it["given"]) if it.get("given") is not None else _v(lg["right"])
                head = f"**{given}**"
            else:
                head = f"Answer shown: **{_v(lg['right'])}**"
            method = _v(lg["explanation"])
            out.append(dict(kind="result", time=stamp(it["time"]) if it.get("time") else "",
                            tag=" · ".join(x for x in (getattr(q, "module_title", ""), it["id"]) if x),
                            title=lg["title"], body=md(head), method=md(method) if method else "",
                            shown=it["state"] == "revealed"))
    return out


class Notes:
    """The student's own lines: in the state of the experiment (module_page.Module._state) when the page has one,
    otherwise in a file beside the answers."""

    def __init__(self, module=None, path=None):
        self.module, self.path = module, path

    def read(self):
        if self.module is not None:
            return list(self.module._state().get("logbook_notes") or [])
        try:
            with open(self.path, encoding="utf-8") as f:
                return list(json.load(f))
        except (OSError, ValueError, TypeError):
            return []

    def write(self, notes):
        if self.module is not None:
            self.module._save_state(logbook_notes=notes)
            return
        if not self.path:
            return
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(notes, f, indent=1)

    def add(self, text, where=None):
        """A line of the student; where = (module id, step n): the step it is filed under (book)."""
        text = str(text).strip()[:2000]
        if not text:
            return
        notes = self.read()
        n = 1 + max([int(x.get("id", 0)) for x in notes] or [0])
        notes.append(dict(id=n, time=stamp(), text=text, **(dict(module=where[0], step=int(where[1])) if where else {})))
        self.write(notes)

    def remove(self, nid):
        self.write([x for x in self.read() if int(x.get("id", 0)) != int(nid)])

    def entries(self):
        return [dict(kind="note", id=int(x.get("id", 0)), time=stamp(x.get("time")), text=x.get("text", ""))
                for x in self.read()]


def entries(quizzes, folder, notes, md):
    """Everything of the logbook, oldest first (an entry without a time, from older answers, comes first)."""
    out = measurements(folder) + results(quizzes, md) + (notes.entries() if notes else [])
    out.sort(key=lambda e: e.get("time") or "")
    return out


# ---------------------------------------------------------------------------------------------- the book, step by step
# Her design of 2026-12-15: the logbook is a notebook of what was learned. One sheet per step of each module (the
# "notebook" of each module in experiment.yml: its title, its questions, the method and what it teaches); a sheet
# fills when the student finishes the step (every question of it answered, or its answer shown): the method, the
# student's own results, what was learned. The student's notes go into the step they were written in; the
# measurements stay, folded, under "Data taken".

def _answers(path):
    """{question id: what the log of the questions says} (quiz._previous), {} if it cannot be read."""
    import quiz
    try:
        return quiz._previous(path)
    except Exception:                       # noqa: BLE001
        return {}


def _plain(answer):
    """An answer of an older log, without its written form: a choice, or a list of numbers."""
    if isinstance(answer, list):
        return "; ".join(f"{x:g}" if isinstance(x, (int, float)) else str(x).rstrip(".") for x in answer)
    return f"{answer:g}" if isinstance(answer, (int, float)) else str(answer or "")


def _live(quizzes):
    """{(quiz name, question id): item} of the questions on the page (their titles, for the older logs)."""
    return {(q.name, it["id"]): it for q in quizzes for it in q.items}


def progress(exp, chosen, quiz_names, quizzes=()):
    """For each chosen module: its steps and their state. [dict(id, title, steps=[dict(n, title, questions,
    answered={qid: dict(right, revealed, shown, title, time)}, state)])]; state: "done", "part" or "todo"."""
    import quiz
    live = _live(quizzes)
    mods = {m["id"]: m for m in exp.get("modules", [])}
    out = []
    for mid in chosen:
        m = mods.get(mid)
        if not m:
            continue
        name = quiz_names.get(mid, "")
        log = _answers(os.path.join(quiz.progress_dir(), f"{name}.jsonl")) if name else {}
        steps = []
        for n, s in enumerate(m.get("notebook") or [], 1):
            qs = list(s.get("questions") or [])
            got = {}
            for qid in qs:
                a = log.get(qid) or {}
                if not (a.get("right") or a.get("revealed")):
                    continue
                it = live.get((name, qid)) or {}
                lg = it.get("log") or {}
                shown = a.get("shown") or (lg["fmt"](a["answer"]) if lg and a.get("right") and a.get("answer")
                                           is not None else "") or _plain(a.get("answer"))
                if not a.get("right"):
                    shown = a.get("shown") or (_v(lg["right"]) if lg else "")
                got[qid] = dict(title=a.get("title") or lg.get("title") or qid, shown=shown,
                                revealed=not a.get("right"), time=stamp(a["time"]) if a.get("time") else "")
            base = [q for q in qs if not q.startswith("X")]           # the Going further never hold a step back
            if base and all(q in got for q in base):
                state = "done"
            elif got:
                state = "part"
            else:
                state = "todo"
            steps.append(dict(n=n, title=s.get("title", ""), questions=qs, answered=got, state=state, spec=s))
        # a step without questions is done once a later step is begun
        for i, st in enumerate(steps):
            if not st["questions"] and any(x["state"] != "todo" for x in steps[i + 1:]):
                st["state"] = "done"
        out.append(dict(id=mid, title=m.get("title", ""), steps=steps))
    return out


def here(prog):
    """(module id, step n) where the student works now: the first step not done of the module of the last answer
    (or of the first module begun and not finished); None without steps."""
    last, where = "", None
    for m in prog:
        for st in m["steps"]:
            for a in st["answered"].values():
                if a["time"] >= last:
                    last, where = a["time"], m
    order = ([where] if where else []) + [m for m in prog if m is not where]
    for m in order:
        for st in m["steps"]:
            if st["state"] != "done":
                return m["id"], st["n"]
    return (prog[-1]["id"], prog[-1]["steps"][-1]["n"]) if prog and prog[-1]["steps"] else None


def _keep_math(md):
    """md, the formulas ($...$) kept as they are for MathJax: markdown would eat their backslashes (\\, becomes ,)."""
    def f(text):
        parts = re.split(r"(\$[^$]+\$)", str(text))
        keep = {f"MATHKEEP{i}X": p for i, p in enumerate(parts) if i % 2}
        out = md("".join(f"MATHKEEP{i}X" if i % 2 else p for i, p in enumerate(parts)))
        for k, v in keep.items():
            out = out.replace(k, v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
        return out
    return f


def book(exp, chosen, quiz_names, quizzes, folder, notes, md):
    """The logbook as the drawer draws it: dict(modules=[...], data=[measurements], loose=[notes without a step])."""
    md = _keep_math(md)
    prog = progress(exp, chosen, quiz_names, quizzes)
    all_notes = notes.read() if notes else []
    tagged = {}
    loose = []
    for x in all_notes:
        e = dict(id=int(x.get("id", 0)), time=stamp(x.get("time")), text=x.get("text", ""))
        if x.get("module") and x.get("step"):
            tagged.setdefault((x["module"], int(x["step"])), []).append(e)
        else:
            loose.append(e)
    now = here(prog)
    mods = []
    for k, m in enumerate(prog, 1):
        steps = []
        for st in m["steps"]:
            s, done = st["spec"], st["state"] == "done"
            res = [dict(q=q, title=a["title"], value=md(a["shown"]) if a["shown"] else "", revealed=a["revealed"])
                   for q, a in sorted(st["answered"].items(), key=lambda kv: kv[1]["time"] or "")]
            steps.append(dict(n=st["n"], title=st["title"], state=st["state"],
                              here=now == (m["id"], st["n"]),
                              method=md(s.get("method", "")) if done and s.get("method") else "",
                              know=[md(t) for t in (s.get("know") or [])] if done else [],
                              results=res, notes=tagged.get((m["id"], st["n"]), [])))
        begun = any(s["state"] != "todo" or s["notes"] for s in steps)
        mods.append(dict(id=m["id"], k=k, title=m["title"], begun=begun,
                         done=bool(steps) and all(s["state"] == "done" for s in steps), steps=steps))
    return dict(modules=mods, data=list(reversed(measurements(folder))), loose=loose, here=list(now) if now else None)

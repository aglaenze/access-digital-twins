"""The logbook of a page (her request of 2026-12-15): the student's scientific notebook, beside the page in the drawer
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

    def add(self, text):
        text = str(text).strip()[:2000]
        if not text:
            return
        notes = self.read()
        n = 1 + max([int(x.get("id", 0)) for x in notes] or [0])
        notes.append(dict(id=n, time=stamp(), text=text))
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

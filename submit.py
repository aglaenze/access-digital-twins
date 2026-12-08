"""The end of an exercise: "Submit your work" (pages, notebooks, beamtimes).

    import submit
    submit.Submit("odin/exercises/iron_bragg_edges", "bsc", quiz=q)      # q: the quiz.Quiz of the page, if any

The button makes the file to hand in for this exercise: a zip with a summary (who, what, when, the score of the
questions), the logbook of the questions, the logbook of the measurements and, for notebooks, the student's notebooks
of the exercise.

A module of a modular experiment (experiments/README.md) is submitted on its own, its id as the mode:

    submit.Submit("odin/experiments/meteorite_water", "m3_sigma", quiz=q, module=True, notebook=False,
                  log=M.folder + "/log.jsonl", title="...: What the rock is made of")

(the texts say "this module"; notebook: code level 3, the student's copy of the page goes with it). The file is kept (TWIN_RUN_ROOT/submissions/<user>/) and offered for download, to send to the teacher
(email, course page). The catalogue of the app then shows the exercise as submitted. A student may submit again: the
newest file counts. progress_summary.py reads the logbooks of a class.
"""
import base64
import datetime
import glob
import html
import io
import json
import os
import zipfile

import ipywidgets as w
from IPython.display import display


def _grow(box):
    """A comment box that grows with its text (nb_tools.autogrow)."""
    import nb_tools
    return nb_tools.autogrow(box)


def _grow_css():
    import nb_tools
    return nb_tools.AUTOGROW_CSS

ROOT = os.path.dirname(os.path.abspath(__file__))           # twin/


def _run_root():
    return os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))


def _web():
    return os.environ.get("TWIN_WEB") == "1"


def _measurements(log, detail=False):
    """Number of measurements and their total time (s), from the logbook of the measurements. detail: also the times
    of the measurements and the seconds the student waited for the server (computation of each measurement)."""
    n, t, times, waited = 0, 0.0, [], 0.0
    try:
        with open(log, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get("action") in ("count", "camera", "polarimetry"):
                    n += 1
                    d = e.get("details", {}) or {}
                    t += float(d.get("t", 0) or 0)
                    waited += float(d.get("compute_time", 0) or 0)
                    if e.get("time"):
                        times.append(e["time"])
    except OSError:
        pass
    return (n, t, times, waited) if detail else (n, t)


def _active_minutes(times, gap=300):
    """The time actually spent: the sum of the gaps between successive actions, a gap longer than `gap` seconds (a
    pause, another tab) counting as `gap`."""
    ts = sorted(datetime.datetime.fromisoformat(x) for x in times if x)
    return round(sum(min((b - a).total_seconds(), gap) for a, b in zip(ts, ts[1:])) / 60, 1)


def _question_times(items, started):
    """For each question: minutes from the opening of the page to its first answer, seconds spent on it (from the
    previous action on the page to its last answer), and the time of each answer."""
    out = {}
    events = sorted((x, i["id"]) for i in items for x in i.get("times", []))
    prev = started
    last_of = {}
    for x, qid in events:
        last_of[qid] = x
    for i in items:
        ts = i.get("times", [])
        if not ts:
            continue
        before = [x for x, q in events if x < ts[0]]
        start = max(before) if before else prev
        rec = dict(times=ts)
        if started:
            rec["first_min"] = round((datetime.datetime.fromisoformat(ts[0])
                                      - datetime.datetime.fromisoformat(started)).total_seconds() / 60, 1)
        if start:
            rec["seconds"] = round((datetime.datetime.fromisoformat(last_of[i["id"]])
                                    - datetime.datetime.fromisoformat(start)).total_seconds())
        out[i["id"]] = rec
    return out


def _who():
    uid = os.environ.get("TWIN_USER", "")
    acc = {}
    if uid:
        try:
            with open(os.path.join(_run_root(), "progress", uid, "account.json"), encoding="utf-8") as f:
                acc = json.load(f)
        except (OSError, ValueError):
            pass
    return uid, acc.get("name") or os.environ.get("TWIN_USER_NAME", ""), acc.get("email") or os.environ.get("TWIN_USER_EMAIL", "")


class Submit:
    def __init__(self, exercise, mode, quiz=None, title=None, module=False, notebook=None, log=None):
        self.exercise, self.mode, self.quiz = exercise.strip("/"), mode, quiz
        self.module = bool(module)                 # a module of a modular experiment: mode = the id of the module
        self.notebook = (mode != "bsc") if notebook is None else bool(notebook)
        self.log = log                             # the logbook of the measurements (default: that of the session)
        what = "module" if self.module else "exercise"
        self.title = title or self._title()
        btn = w.Button(description="Submit my work", icon="paper-plane", button_style="primary", layout=w.Layout(width="auto"))
        out = w.HTML()
        btn.on_click(lambda _: setattr(out, "value", self.make()))
        self.comment = _grow(w.Textarea(placeholder=f"What did you think of this {what}? What was clear, what was hard, what "
                                              "would you change? (optional)",
                                  layout=w.Layout(width="100%")))
        uid, name, _ = _who()
        if _web():
            text = (f'<p>When you are done, write what you thought of the {what} below (optional) and click '
                    '<b>Submit my work</b>: your answers, the time you spent and your comment are sent to your teacher. '
                    '<b>Everything is anonymous</b>: no name is asked or kept, your comment is read without knowing who '
                    'wrote it. You can submit again later: the newest submission counts.</p>')
        else:
            who = f"as <b>{html.escape(name)}</b>" if name else "(no account: the file will not carry your name)"
            nb = (" and your notebook" + ("" if self.module else "s")) if self.notebook else ""
            text = (f'<p>When you are done, you may write what you thought of the {what} below (optional), then '
                    f'submit your work {who}: a file is made with your answers, your measurements{nb}. '
                    f'Download it and send it to your teacher. You can submit again later: the newest file counts.'
                    + (" Save your notebook first (<i>Save</i> in the app, or Ctrl+S)." if self.notebook else "")
                    + '</p>')
        display(w.VBox([w.HTML('<div class="twq-q">Submit</div>' + text),
                        w.HTML(_grow_css() + f"<b>Your comments on the {what}</b>"), self.comment,
                        w.HBox([btn]), out]).add_class("twq"))      # (in a row: the button keeps its own width)

    def _send_web(self, uid, now, summary, comment, rr, instr):
        """Online version: the anonymous record of this submission for the statistics of the class (web_results)."""
        import web_results
        import web_user
        qs = [i for i in (self.quiz.items if self.quiz is not None else []) if i["kind"] != "solution"]
        if self.module:                            # its section in a page of several (<page>#<module>), or its own page
            started = (web_user.opened(f"#{self.mode}", within=self.exercise)
                       or web_user.opened(f"/{self.mode}.ipynb", within=self.exercise))
        else:
            page = os.path.basename(self.exercise)
            started = web_user.opened(page) or web_user.opened(self.exercise)
        minutes = None
        if started:
            minutes = round((now - datetime.datetime.fromisoformat(started)).total_seconds() / 60, 1)
        n, t, mtimes, waited = _measurements(
            self.log or os.path.join(rr, instr, os.environ.get(f"{instr.upper()}_SESSION") or uid, "log.jsonl"),
            detail=True)
        items = self.quiz.items if self.quiz else []
        qtimes = _question_times(items, started)
        all_times = [started, now.isoformat(timespec="seconds")] + mtimes + [x for i in items for x in i.get("times", [])]
        try:
            import intro_widgets                   # the interactive pictures of the page, if any: how much they were used
            pictures = dict(intro_widgets.USAGE)
        except Exception:
            pictures = {}
        web_results.send("submitted", uid, dict(
            exercise=self.exercise, mode=self.mode, module=self.module, title=self.title, started=started, minutes=minutes,
            active_minutes=_active_minutes(all_times), summary=summary, questions=len(qs),
            right=sum(i["state"] == "right" for i in qs),
            revealed=sum(i["state"] == "revealed" for i in qs),
            first_try=sum(i["state"] == "right" and i["tries"] == 1 for i in qs),
            measurements=n, measured_seconds=t, first_measurement=min(mtimes) if mtimes else None,
            waited_seconds=round(waited, 1), pictures=pictures, comment=comment,
            answers=[dict(id=i["id"], text=i["text"][:200], state=i["state"], tries=i["tries"],
                          answers=[str(a)[:80] for a in i["answers"]], **qtimes.get(i["id"], {}))
                     for i in items]))
        took = f" You worked on it for {minutes:.0f} minutes." if minutes else ""
        return (f'<div class="twq-fb twq-ok"><b>Thank you!</b> Your work was sent at {now:%H:%M}. '
                f'{html.escape(summary)}{took} You may change your answers or your comment and submit again.</div>')

    def _title(self):
        try:
            import yaml
            name = "experiment.yml" if self.module else "exercise.yml"
            with open(os.path.join(ROOT, self.exercise, name), encoding="utf-8") as f:
                return yaml.safe_load(f).get("title", self.exercise)
        except Exception:
            return self.exercise

    def make(self):
        uid, name, email = _who()
        now = datetime.datetime.now()
        instr = self.exercise.split("/")[0]
        ex = os.path.basename(self.exercise)
        rr = _run_root()
        prog = os.path.join(rr, "progress", *([uid] if uid else []))
        summary = self.quiz.summary_text() if self.quiz is not None else "No questions on this page."
        comment = self.comment.value.strip()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("summary.html", (
                f"<html><head><meta charset='utf-8'><title>{html.escape(self.title)}</title></head>"
                f"<body style='font-family:sans-serif'><h2>{html.escape(self.title)} ({self.mode})</h2>"
                f"<p><b>{html.escape(name or '(no name)')}</b> {html.escape(email)} · account {html.escape(uid or '-')}</p>"
                f"<p>Submitted {now:%Y-%m-%d %H:%M}</p><p>{html.escape(summary)}</p>"
                f"<h3>Comments on the exercise</h3><p>{html.escape(comment) or '(none)'}</p></body></html>"))
            z.writestr("submission.json", json.dumps(dict(            # read by progress_summary.py (teachers)
                name=name, email=email, account=uid, exercise=self.exercise, mode=self.mode, title=self.title,
                submitted=now.isoformat(timespec="minutes"), quiz=self.quiz.name if self.quiz is not None else None,
                summary=summary, comment=comment), indent=1))
            if self.quiz is not None:
                for ext in (".jsonl", ".meta.json"):
                    f = os.path.join(prog, self.quiz.name + ext)
                    if os.path.isfile(f):
                        z.write(f, "questions/" + os.path.basename(f))
            sess = os.environ.get(f"{instr.upper()}_SESSION") or uid
            f = self.log or (os.path.join(rr, instr, sess, "log.jsonl") if sess else "")
            if f and os.path.isfile(f):
                z.write(f, f"measurements_{instr}.jsonl")
            if self.notebook and uid:
                mine = f"{self.mode}.ipynb" if self.module else "*.ipynb"     # a module: its own notebook only
                for f in glob.glob(os.path.join(ROOT, "work", uid, f"{instr}_{ex}", mine)):
                    z.write(f, "notebooks/" + os.path.basename(f))
            for f, arc in getattr(self, "extra_files", ()):      # e.g. the proposal of a free beamtime (proposal.md)
                if os.path.isfile(f):
                    z.write(f, arc)
        data = buf.getvalue()
        fname = f"{uid or 'student'}_{instr}_{ex}_{self.mode}_{now:%Y%m%d_%H%M}.zip"
        try:
            d = os.path.join(rr, "submissions", uid or "no_account")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, fname), "wb") as f:
                f.write(data)
            if uid:
                os.makedirs(prog, exist_ok=True)
                p = os.path.join(prog, "submitted.json")
                done = {}
                if os.path.isfile(p):
                    with open(p, encoding="utf-8") as f:
                        done = json.load(f)
                done[f"{self.exercise}:{self.mode}"] = now.isoformat(timespec="minutes")
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(done, f)
        except (OSError, ValueError):
            pass
        if _web():
            return self._send_web(uid, now, summary, comment, rr, instr)
        b64 = base64.b64encode(data).decode()
        return (f'<div class="twq-fb twq-ok"><b>Submitted</b> {now:%Y-%m-%d %H:%M}. {html.escape(summary)}<br>'
                f'A window opens to save the file: save it, then send it to your teacher (email, course page). '
                f'If no window opens: <a download="{fname}" href="data:application/zip;base64,{b64}" '
                f'data-twin-autodownload="1"><b>download the file</b></a> ({len(data) // 1024 + 1} kB).</div>')


# --------------------------------------------------------------------------- a page of several modules
def logbook_summary(quiz_name, quiz=None):
    """The questions of one module from its logbook (all the sessions, also a section not opened this time):
    {questions, right, first_try, revealed, summary, answers, log, meta}; the texts of the questions from quiz (a
    quiz.Quiz of this session) when it has them."""
    import quiz as Q
    d = Q.progress_dir()
    try:
        with open(os.path.join(d, quiz_name + ".meta.json"), encoding="utf-8") as f:
            total = int(json.load(f).get("questions", 0))
    except (OSError, ValueError, TypeError):
        total = 0
    log = os.path.join(d, quiz_name + ".jsonl")
    seen = {}
    try:
        with open(log, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                s = seen.setdefault(e.get("question"), dict(state="open", tries=0, answers=[], times=[], first=None))
                s["times"].append(str(e.get("time", "")).replace(" ", "T"))
                if e.get("answer") == "revealed":
                    if s["state"] == "open":
                        s["state"] = "revealed"
                    continue
                s["tries"] += 1
                s["answers"].append(e.get("answer"))
                if s["first"] is None:
                    s["first"] = bool(e.get("right"))
                if e.get("right") and s["state"] == "open":
                    s["state"] = "right"
    except OSError:
        pass
    texts = {i["id"]: i["text"] for i in (quiz.items if quiz is not None else []) if i["kind"] != "solution"}
    total = max(total, len(texts))
    right = sum(s["state"] == "right" for s in seen.values())
    first = sum(s["state"] == "right" and bool(s["first"]) for s in seen.values())
    revealed = sum(s["state"] == "revealed" for s in seen.values())
    answers = [dict(id=k, text=texts.get(k, "")[:200], state=s["state"], tries=s["tries"],
                    answers=[str(a)[:80] for a in s["answers"]], times=s["times"]) for k, s in seen.items()]
    summary = (f"{right} of {total} questions answered right ({first} at the first try), {revealed} answers shown."
               if total else "No questions answered.")
    return dict(questions=total, right=right, first_try=first, revealed=revealed, summary=summary, answers=answers,
                log=log, meta=log[:-len(".jsonl")] + ".meta.json")


class PageSubmit:
    """Submit for a page of several modules (module_page.Experiment.submit): one comment and one button at the end of
    the page, for all its modules. The file holds the questions of every module, the logbook of the measurements and
    the code the student wrote (code level 3, with the result of its test). The record of each module stays its own
    (the catalogue, the progress of the app and the Live view of a class follow each module: mode = the id of the
    module); the comment and the measurements go with the record of the first module of the page."""

    def __init__(self, exercise, parts, title, log=None, state=None):
        # parts: [dict(mode=<module id>, title, quiz_name, quiz=<quiz.Quiz or None>)]; state(): the state of the
        # proposal (own_code, own_result: the code of level 3 and the result of its test)
        self.exercise, self.parts, self.title, self.log = exercise.strip("/"), list(parts), title, log
        self.state = state or (lambda: {})
        btn = w.Button(description="Submit my work", icon="paper-plane", button_style="primary",
                       layout=w.Layout(width="auto"))
        out = w.HTML()
        btn.on_click(lambda _: setattr(out, "value", self.make()))
        self.comment = _grow(w.Textarea(placeholder="What did you think of these modules? What was clear, what was hard, "
                                              "what would you change? (optional)",
                                  layout=w.Layout(width="100%")))
        uid, name, _ = _who()
        n = len(self.parts)
        what = "the module" if n == 1 else f"the {n} modules of this page"
        if _web():
            text = (f'<p>When you are done, write what you thought of {what} below (optional) and click '
                    '<b>Submit my work</b>: your answers, the time you spent and your comment are sent to your teacher. '
                    '<b>Everything is anonymous</b>: no name is asked or kept. You can submit again later: the newest '
                    'submission counts.</p>')
        else:
            who = f"as <b>{html.escape(name)}</b>" if name else "(no account: the file will not carry your name)"
            text = (f'<p>When you are done, you may write what you thought of {what} below (optional), then submit '
                    f'your work {who}: one file with your answers to all the modules, your measurements and the code '
                    'you wrote. Download it and send it to your teacher. You can submit again later: the newest file '
                    'counts.</p>')
        display(w.VBox([w.HTML('<div class="twq-q">Submit</div>' + text),
                        w.HTML(_grow_css() + "<b>Your comments</b>"), self.comment, w.HBox([btn]), out]).add_class("twq"))

    def code(self):
        """{module id: {code, test}} of the modules of this page where the student wrote code. A module may have
        several blocks ("<module>:<name>" in the state): their code is joined, one heading per block; the test is
        passed when every block with a test passed. The free block of the end of the page ("page:free") goes with the
        first module of the page (as the comment and the measurements do)."""
        st = self.state() or {}
        code, res = st.get("own_code") or {}, st.get("own_result") or {}
        first = self.parts[0]["mode"] if self.parts else None
        out = {}
        for key, text in code.items():
            mid = key.split(":")[0]
            mid = first if mid == "page" else mid
            if mid not in {p["mode"] for p in self.parts} or not str(text).strip():
                continue
            o = out.setdefault(mid, dict(code="", oks=[]))
            label = key.split(":", 1)[1] if ":" in key else "main"
            o["code"] += f"# ---- block {label} ----\n{text.rstrip()}\n\n"
            ok = (res.get(key) or {}).get("ok")
            if ok is not None:
                o["oks"].append(bool(ok))
        return {m: dict(code=o["code"], test=(dict(ok=all(o["oks"])) if o["oks"] else None)) for m, o in out.items()}

    def make(self):
        uid, name, email = _who()
        now = datetime.datetime.now()
        instr = self.exercise.split("/")[0]
        ex = os.path.basename(self.exercise)
        rr = _run_root()
        prog = os.path.join(rr, "progress", *([uid] if uid else []))
        comment = self.comment.value.strip()
        sums = {p["mode"]: logbook_summary(p["quiz_name"], p.get("quiz")) for p in self.parts}
        code = self.code()
        tot = {k: sum(s[k] for s in sums.values()) for k in ("questions", "right", "first_try", "revealed")}
        summary = (f"{tot['right']} of {tot['questions']} questions answered right ({tot['first_try']} at the first "
                   f"try), {tot['revealed']} answers shown, in {len(self.parts)} module"
                   f"{'s' if len(self.parts) > 1 else ''}.")

        def own(mode):
            if mode not in code:
                return ""
            ok = (code[mode].get("test") or {}).get("ok")
            return "code written, test passed" if ok else "code written, test not passed" if ok is False else "code written"

        rows = "".join(f"<tr><td>{html.escape(p['title'])}</td><td>{html.escape(sums[p['mode']]['summary'])}</td>"
                       f"<td>{own(p['mode'])}</td></tr>" for p in self.parts)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("summary.html", (
                f"<html><head><meta charset='utf-8'><title>{html.escape(self.title)}</title></head>"
                f"<body style='font-family:sans-serif'><h2>{html.escape(self.title)}</h2>"
                f"<p><b>{html.escape(name or '(no name)')}</b> {html.escape(email)} · account {html.escape(uid or '-')}</p>"
                f"<p>Submitted {now:%Y-%m-%d %H:%M}</p><p>{html.escape(summary)}</p>"
                f"<table border=1 cellpadding=4 style='border-collapse:collapse'><tr><th>module</th><th>questions</th>"
                f"<th>own analysis</th></tr>{rows}</table>"
                f"<h3>Comments</h3><p>{html.escape(comment) or '(none)'}</p></body></html>"))
            z.writestr("submission.json", json.dumps(dict(            # read by progress_summary.py (teachers)
                name=name, email=email, account=uid, exercise=self.exercise, mode="modules", title=self.title,
                submitted=now.isoformat(timespec="minutes"), summary=summary, comment=comment,
                parts=[dict(mode=p["mode"], title=p["title"], quiz=p["quiz_name"],
                            **{k: sums[p["mode"]][k] for k in ("questions", "right", "first_try", "revealed")})
                       for p in self.parts]), indent=1))
            for p in self.parts:
                s = sums[p["mode"]]
                for f in (s["log"], s["meta"]):
                    if os.path.isfile(f):
                        z.write(f, "questions/" + os.path.basename(f))
            for mode, c in code.items():
                ok = (c.get("test") or {}).get("ok")
                z.writestr(f"code/{mode}.py", f"# {self.title}: {mode}\n# test of the result: "
                                              f"{'passed' if ok else 'not passed' if ok is False else 'not run'}\n\n"
                                              + c["code"])
            if self.log and os.path.isfile(self.log):
                z.write(self.log, f"measurements_{instr}.jsonl")
        data = buf.getvalue()
        fname = f"{uid or 'student'}_{instr}_{ex}_modules_{now:%Y%m%d_%H%M}.zip"
        try:
            d = os.path.join(rr, "submissions", uid or "no_account")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, fname), "wb") as f:
                f.write(data)
            if uid:
                os.makedirs(prog, exist_ok=True)
                p = os.path.join(prog, "submitted.json")
                done = {}
                if os.path.isfile(p):
                    with open(p, encoding="utf-8") as f:
                        done = json.load(f)
                for part in self.parts:          # each module of the page (the catalogue follows each module)
                    done[f"{self.exercise}:{part['mode']}"] = now.isoformat(timespec="minutes")
                with open(p, "w", encoding="utf-8") as f:
                    json.dump(done, f)
        except (OSError, ValueError):
            pass
        if _web():
            return self._send_web(uid, now, summary, sums, code, comment, rr, instr)
        b64 = base64.b64encode(data).decode()
        return (f'<div class="twq-fb twq-ok"><b>Submitted</b> {now:%Y-%m-%d %H:%M}. {html.escape(summary)}<br>'
                f'A window opens to save the file: save it, then send it to your teacher (email, course page). '
                f'If no window opens: <a download="{fname}" href="data:application/zip;base64,{b64}" '
                f'data-twin-autodownload="1"><b>download the file</b></a> ({len(data) // 1024 + 1} kB).</div>')

    def _send_web(self, uid, now, summary, sums, code, comment, rr, instr):
        """Online version: one anonymous record per module (the Live view and the Excel file of a class follow each
        module); the comment and the measurements (those of the page: one proposal folder) with the first one."""
        import web_results
        import web_user
        n, t, mtimes, waited = _measurements(
            self.log or os.path.join(rr, instr, os.environ.get(f"{instr.upper()}_SESSION") or uid, "log.jsonl"),
            detail=True)
        first_started = None
        for k, p in enumerate(self.parts):
            s = sums[p["mode"]]
            started = (web_user.opened(f"#{p['mode']}", within=self.exercise)
                       or web_user.opened(f"/{p['mode']}.ipynb", within=self.exercise))
            first_started = first_started or started
            minutes = None
            if started:
                minutes = round((now - datetime.datetime.fromisoformat(started)).total_seconds() / 60, 1)
            qtimes = [x for a in s["answers"] for x in a["times"]]
            c = code.get(p["mode"])
            web_results.send("submitted", uid, dict(
                exercise=self.exercise, mode=p["mode"], module=True,
                title=f"{self.title}: {p['title']}", started=started, minutes=minutes,
                active_minutes=_active_minutes([started, now.isoformat(timespec="seconds")] + qtimes)
                if started else None,
                summary=s["summary"], questions=s["questions"], right=s["right"], revealed=s["revealed"],
                first_try=s["first_try"],
                measurements=n if k == 0 else None, measured_seconds=t if k == 0 else None,
                first_measurement=(min(mtimes) if mtimes else None) if k == 0 else None,
                waited_seconds=round(waited, 1) if k == 0 else None,
                comment=comment if k == 0 else "",
                own_code=(c["code"][:4000] if c else None),
                own_test=((c.get("test") or {}).get("ok") if c else None),
                answers=[dict(id=a["id"], text=a["text"], state=a["state"], tries=a["tries"], answers=a["answers"],
                              times=a["times"]) for a in s["answers"]]))
        minutes = None
        if first_started:
            minutes = round((now - datetime.datetime.fromisoformat(first_started)).total_seconds() / 60, 1)
        took = f" You worked on it for {minutes:.0f} minutes." if minutes else ""
        return (f'<div class="twq-fb twq-ok"><b>Thank you!</b> Your work was sent at {now:%H:%M}. '
                f'{html.escape(summary)}{took} You may change your answers or your comment and submit again.</div>')

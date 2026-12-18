"""What the start page of an online class tells the server about a student, besides the pages they open (web_class.py:
Voila serves the class; container/voila_launch.py adds this handler to it).

    GET <base>/twin-class/ping?sid=<id>&name=<name>&help=1|0&page=<page>

  * sid: the anonymous id of the browser (tree-lab.html, as each page gets ?sid=); the student is "anon_<sid>";
  * name (a named class): the name typed on the start page, kept at once, so that the student appears in the Live
    view of the teacher as soon as the name is typed, before any page is opened (her request of 2026-11-27);
  * help=1: "Call for help" (the button at the bottom right of the pages): the Live view of the teacher shows it and notifies;
    help=0: the student cancels it (or the teacher's visit is done). page: the page the student is on (or "").

    POST <base>/twin-class/ping {sid, kind, text, page, quote}   "Ask your teacher" (the speech bubble next to the hand,
    her request of 2026-12-18): an anonymous question (kind "question") or a comment on a place of a page that is not
    clear (kind "comment", quote: the words the student selected there). Kept in web.json under "messages"; the
    teacher answers in the Live view (classes.answer_message); the page reads the answers at its next ping.

Everything goes to progress/anon_<sid>/web.json (the file web_user.py writes when a page is opened, and classes.live
reads): name, class, seen (last ping), help = {since, page}. Behind the class password like every page (GET only: no
form, so no XSRF token is needed; nothing secret is returned).
"""
import datetime
import json
import os
import re

from jupyter_server.base.handlers import JupyterHandler
from tornado import web


def _run_root():
    return os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))


MAX_MESSAGES = 300          # per student and class: unlimited in practice ("ask as many as you like")


def mine(info):
    """The messages of a student, as their page shows them (the teacher's answers with them)."""
    return [{k: m.get(k) for k in ("id", "kind", "text", "quote", "page", "at", "answer", "answered")}
            for m in info.get("messages") or []]


def record(sid, name=None, help=None, page="", klass=None, now=None, ask=None):
    """Updates progress/anon_<sid>/web.json; returns its content."""
    if not re.fullmatch(r"[a-z0-9]{6,16}", sid or ""):
        raise ValueError("not a student id")
    now = (now or datetime.datetime.now()).isoformat(timespec="seconds")
    folder = os.path.join(_run_root(), "progress", "anon_" + sid)
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, "web.json")
    try:
        with open(p, encoding="utf-8") as f:
            info = json.load(f)
    except (OSError, ValueError):
        info = {}
    klass = klass if klass is not None else os.environ.get("TWIN_CLASS", "")
    if klass:
        info["class"] = klass
    if name:
        info["name"] = " ".join(str(name).split())[:80]
    info.setdefault("opened", {})
    info["seen"] = now
    if help is True:
        info["help"] = dict(since=(info.get("help") or {}).get("since") or now, page=str(page or "")[:300])
    elif help is False:
        info.pop("help", None)
    if ask:
        text = str(ask.get("text") or "").strip()[:2000]
        if not text:
            raise ValueError("an empty message")
        msgs = info.setdefault("messages", [])
        if len(msgs) >= MAX_MESSAGES:
            raise ValueError("too many messages")
        msgs.append(dict(id=(max((m.get("id", 0) for m in msgs), default=0) + 1),
                         kind="comment" if ask.get("kind") == "comment" else "question", text=text,
                         quote=str(ask.get("quote") or "").strip()[:400], page=str(ask.get("page") or page or "")[:300],
                         at=now, answer=None, answered=None))
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    os.replace(tmp, p)
    return info


class Ping(JupyterHandler):
    @web.authenticated
    def get(self):
        h = self.get_argument("help", "")
        try:
            info = record(self.get_argument("sid", ""), name=self.get_argument("name", ""),
                          help=True if h == "1" else False if h == "0" else None, page=self.get_argument("page", ""))
        except ValueError as e:
            raise web.HTTPError(400, str(e))
        self.set_header("Content-Type", "application/json")
        self.set_header("Cache-Control", "no-store")
        self.finish(json.dumps(dict(ok=True, help=bool(info.get("help")), name=info.get("name", ""), messages=mine(info))))

    @web.authenticated
    def post(self):
        """A question or a comment for the teacher (the XSRF token of the page goes with it, as for the finder)."""
        try:
            d = json.loads(self.request.body or b"{}")
            info = record(str(d.get("sid", "")), ask=dict(kind=d.get("kind"), text=d.get("text"), quote=d.get("quote"),
                                                         page=d.get("page")))
        except ValueError as e:
            raise web.HTTPError(400, str(e))
        self.set_header("Content-Type", "application/json")
        self.set_header("Cache-Control", "no-store")
        self.finish(json.dumps(dict(ok=True, messages=mine(info))))

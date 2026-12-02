"""What the student may change in a measurement already taken: its title (a wrong name typed), in the logbook of the
session and in the NeXus file; or delete it (a failed measurement). Used by VirtualOdin.rename and VirtualLoki.rename,
measure_control.py and the list of files of the pages (measure_panel.file_browser).

A deleted file is gone from the folder, but its line stays in the logbook, marked "deleted" (the beam time it used
was used: the teacher still sees it), and its number is never given again (last_number reads the logbook too), as the
run numbers of ESS."""
import json
import os
import re


def rename(folder, log_file, file, title):
    title = str(title).strip()
    if not title:
        raise ValueError("the new title is empty")
    name = os.path.basename(file)
    path = os.path.join(folder, name)
    if not os.path.isfile(path):
        raise ValueError(f"no file {name} in this session")
    import h5py
    with h5py.File(path, "r+") as f:
        if "entry/title" in f:
            del f["entry/title"]
        f["entry/title"] = title
    lines = []
    with open(log_file, encoding="utf-8") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                lines.append(line)
                continue
            if (e.get("details") or {}).get("file") == name:
                e["details"]["title"] = title
                line = json.dumps(e, ensure_ascii=False) + "\n"
            lines.append(line)
    tmp = log_file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.writelines(lines)
    os.replace(tmp, log_file)


def _mark(log_file, names, **changes):
    """Changes the details of the logbook lines of these files (the logbook rewritten in one go)."""
    if not os.path.isfile(log_file):
        return
    names = set(names)
    lines = []
    with open(log_file, encoding="utf-8") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                lines.append(line)
                continue
            if (e.get("details") or {}).get("file") in names:
                e["details"].update(changes)
                line = json.dumps(e, ensure_ascii=False) + "\n"
            lines.append(line)
    tmp = log_file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.writelines(lines)
    os.replace(tmp, log_file)


def retitle(folder, names, title, keep_angle=True):
    """A new title for files of a folder (the list of files of a page: NeXus files written by the panel or by NICOS);
    the images of a tomography keep their " rot=<angle>" (they stay one tomography). The logbook of the folder
    (log.jsonl), if any, follows."""
    title = str(title).strip()
    if not title:
        raise ValueError("the new title is empty")
    import h5py
    new = {}
    for name in names:
        path = os.path.join(folder, os.path.basename(name))
        if not os.path.isfile(path):
            raise ValueError(f"no file {name} in this folder")
        with h5py.File(path, "r+") as f:
            old = f["entry/title"][()] if "entry/title" in f else b""
            old = old.decode("utf-8", "replace") if isinstance(old, bytes) else str(old)
            m = re.search(r" rot=-?[\d.]+$", old) if keep_angle else None
            t = title + (m.group(0) if m else "")
            if "entry/title" in f:
                del f["entry/title"]
            f["entry/title"] = t
            new[os.path.basename(name)] = t
    log = os.path.join(folder, "log.jsonl")
    for name, t in new.items():
        _mark(log, [name], title=t)


def delete(folder, names):
    """Deletes files of a folder (a failed measurement, or a whole tomography); their lines in the logbook are marked
    deleted (kept: the beam time was used), and their numbers are not given again (last_number)."""
    gone = []
    for name in names:
        path = os.path.join(folder, os.path.basename(name))
        if os.path.isfile(path):
            os.remove(path)
            gone.append(os.path.basename(name))
    _mark(os.path.join(folder, "log.jsonl"), gone, deleted=True)
    return gone


def last_number(folder, prefix, exts=(".nxs",)):
    """The highest run number of a folder (files <prefix>NNNNNN<ext>), the deleted files of its logbook included: the
    next measurement never takes the number of a deleted one."""
    nums = []
    n0 = len(prefix)
    for f in os.listdir(folder) if os.path.isdir(folder) else []:
        if f.startswith(prefix) and f.endswith(tuple(exts)) and f[n0:n0 + 6].isdigit():
            nums.append(int(f[n0:n0 + 6]))
    log = os.path.join(folder, "log.jsonl")
    if os.path.isfile(log):
        with open(log, encoding="utf-8") as fh:
            for line in fh:
                try:
                    f = (json.loads(line).get("details") or {}).get("file") or ""
                except ValueError:
                    continue
                if f.startswith(prefix) and f[n0:n0 + 6].isdigit():
                    nums.append(int(f[n0:n0 + 6]))
    return max(nums, default=0)

"""The power of the source: a state of the facility, read by the students, never set by them.

ESS starts its user programme at 2 MW and is designed for 5 MW (3 MW: a step on the way). The linac always accelerates
the same beam: a peak current of 62.5 mA in pulses of 2.86 ms, 14 per second (4 % of the time), so 178.6 µC of protons
per pulse at every power. What the power sets is the ENERGY of the protons, P = E x 62.5 mA x 0.04: 0.8 GeV at 2 MW
(the linac at the start of the user programme), 2.0 GeV at 5 MW (design); 1.2 GeV at 3 MW is computed the same way
(no published stage). Sources: ESS linac papers (LINAC2022 MO1PA02, IPAC2022 TUIYGD1; Phys. Scr. 93 (2018) 014001).
The neutrons made are proportional to the power (VirtualOdin.power_mw, VirtualLoki.power_mw: the McStas models are
normalized at 2 MW and scaled; a proton of higher energy makes more neutrons). Every measurement writes the proton
charge it received (and the energy of the protons): dividing by the charge corrects the pulse-to-pulse fluctuations
and the beam stops, but NOT a change of power, since the charge per pulse is the same at every power: an open beam and
a sample must be measured at the same power (or the ratio of the powers applied).

It is not a setting of a measurement (as at ESS, where the accelerator delivers it), but of the source as a whole:
  * in a class, the teacher fixes it (always: classes.py, settings.power_mw): the students read it;
  * otherwise the user of the app chooses it on the beam status screen (chip "Beam" of the top bar of the app,
    /twin/source_power, written in TWIN_RUN_ROOT/source_power.json, for the twin on this computer);
  * 2 MW by default (ESS at the start of its user programme).
current() is read again at each measurement (VirtualOdin.power_mw and VirtualLoki.power_mw follow it, in the pages and
in the twin server driven by NICOS, where source_power is a read-only value), so a change applies to the next
measurement.

    import source_power
    power = source_power.control(odin)          # a read-only line: the power now and what it means, kept up to date
"""
import json
import os

CHOICES = [("2 MW (ESS at the start of its user programme)", 2.0), ("3 MW (on the way to the design power)", 3.0),
           ("5 MW (ESS design power)", 5.0)]
PEAK_MA = 62.5                   # peak proton current in a pulse [mA], the same at every power
PULSE_MS = 1000 * 0.04 / 14      # pulse length [ms]: 4 % duty factor at 14 Hz (2.857 ms, "2.86 ms")
PULSE_HZ = 14
CHARGE_PER_PULSE_UC = PEAK_MA * PULSE_MS      # protons per pulse [µC] (mA x ms): 178.6, at every power
MODEL_MW = 2.0                   # power at which the McStas models of the twins are normalized
DEFAULT_MW = 2.0                 # ESS at the start of its user programme: the default everywhere (her choice, 2026-11-26)


def _file():
    root = os.environ.get("TWIN_RUN_ROOT", os.path.join(os.path.expanduser("~"), "McStas_runs", "twin"))
    return os.path.join(root, "source_power.json")


def fixed():
    """The power fixed by the teacher for the class of this server (MW), or None."""
    try:
        import classes
        v = classes.setting("power_mw")
        return float(v) if v else None
    except Exception:
        return None


def fixed_by():
    """The title of the class that fixes the power (the class of this server, or the class open on this computer), or
    None."""
    try:
        import classes
        c = classes.current()
        if not (c and c.get("settings", {}).get("power_mw")):
            st = classes.open_status()
            c = classes.load(st["code"]) if st else None
        return c["title"] if c and c.get("settings", {}).get("power_mw") else None
    except Exception:
        return None


def fixed_here():
    """fixed(), or else the power fixed for the class open on this computer (the twin server of NICOS and the pages
    of the app are started outside the class, without TWIN_CLASS)."""
    f = fixed()
    if f:
        return f
    try:
        import classes
        st = classes.open_status()
        v = classes.load(st["code"]).get("settings", {}).get("power_mw") if st else None
        return float(v) if v else None
    except Exception:
        return None


def machine():
    """The power set for the twin on this computer (teacher view of the app), or None."""
    try:
        with open(_file(), encoding="utf-8") as f:
            v = json.load(f).get("power_mw")
        return float(v) if v else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def set_machine(mw):
    """Sets the power of the twin on this computer (outside a class that fixes it)."""
    mw = float(mw)
    if mw not in [v for _, v in CHOICES]:
        raise ValueError(f"source power: one of {[v for _, v in CHOICES]} MW")
    os.makedirs(os.path.dirname(_file()), exist_ok=True)
    with open(_file(), "w", encoding="utf-8") as f:
        json.dump({"power_mw": mw}, f)
    return mw


def proton_energy_gev(mw):
    """Energy of the protons [GeV] for a beam power mw [MW]: P = E x I_peak x duty factor (0.8 GeV at 2 MW, 2 at 5)."""
    return float(mw) / (PEAK_MA * 1e-3 * PULSE_MS * 1e-3 * PULSE_HZ) / 1e3


def current():
    """The power of the source now (MW): the teacher's for the class, else the setting of this computer, else 2 MW."""
    return fixed_here() or machine() or DEFAULT_MW


def default():
    return current()


def describe(mw=None):
    """What the student reads: the power, who set it, what it means."""
    mw = current() if mw is None else mw
    what = {2.0: "ESS at the start of its user programme", 3.0: "on the way to the design power",
            5.0: "the design power of ESS"}.get(mw, "")
    in_class = bool(os.environ.get("TWIN_CLASS"))
    who = ("set by your teacher for the class" if fixed_here()
           else "the power of the source today" if in_class
           else "chosen on the beam status screen of the app (Beam, top bar)")
    # (short: the details are on the beam status screen of the app; her remark of 2026-11-26)
    return f"<b>{mw:g} MW</b>{' (' + what + ')' if what else ''}, protons of {proton_energy_gev(mw):.1f} GeV, {who}."


def control(instrument, description="Source power", width="100%"):
    """A read-only line: the power of the source and what it means. It follows a change made in the app while the page
    is open (read again every 2 s, as instrument.power_mw at each measurement)."""
    import threading
    import time
    import ipywidgets as w
    line = w.HTML(value=describe(), description=description, style={"description_width": "initial"},
                  layout=w.Layout(width=width))

    def follow():
        while True:
            time.sleep(2)
            try:
                v = describe()
                if v != line.value:
                    line.value = v
            except Exception:                    # noqa: BLE001 (kernel shutting down)
                return
    threading.Thread(target=follow, daemon=True).start()
    return line


def lockable(widget):
    """Nothing to lock: the student does not set the power (kept for the pages that call it)."""
    return []

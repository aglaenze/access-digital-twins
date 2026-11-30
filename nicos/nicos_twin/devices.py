"""NICOS devices of the digital twins: thin clients of the twin server (twin/twin_server.py).

The virtual instrument (McStas, hybrid model, NeXus writing) runs in its own process and Python environment; these
NICOS devices only send orders over HTTP (standard library), exactly like the console twin_console.py:
  * TwinMotor / TwinSwitch: a device of the twin (stage_x, shutter, choppers...) seen as a NICOS Moveable;
  * TwinReadable: a read-only value that follows from the settings (chopper speeds and delays...);
  * TwinDetector: a NICOS Measurable; count(t=10) asks the twin to count, then returns the number of counts and the
    file number, and sends the detector image to the live-view panel of the GUI. As at ESS (file-writer), the file
    goes to the proposal folder <dataroot>/<instrument>/<proposal>/raw, with the experiment title, and a
    proposal number must be set first;
  * TwinExperiment: the ESS experiment (proposal, users, samples, as in the "Experiment" panel of the ESS GUI),
    without the "current" symlinks (Windows forbids symlinks to ordinary users).
"""
import json
import os
import threading
import time
import urllib.error
import urllib.request

import numpy as np

from nicos import session
from nicos.core import MASTER, ArrayDesc, CommunicationError, DeviceMixinBase, HasLimits, InvalidValueError, Measurable, Moveable, NicosError, \
    Override, Param, Readable, Value, anytype, status
from nicos.devices.experiment import Experiment
from nicos_ess.devices.experiment import EssExperiment
from nicos_ess.devices.sample import EssSample


def _request(url, path, data=None, timeout=3600):
    req = urllib.request.Request(url + path, method="POST" if data is not None else "GET",
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        msg = json.loads(e.read()).get("error", str(e))
        if e.code == 400:
            raise InvalidValueError(msg) from None
        raise NicosError(msg) from None
    except urllib.error.URLError:
        raise CommunicationError(f"no answer from the twin server at {url}: is it running?") from None


def proposal_folder():
    """Raw-data folder of the current proposal, as the ESS file-writer: <dataroot>/<instrument>/<proposal>/raw."""
    exp = session.experiment
    return os.path.join(exp.dataroot, exp.proposalpath_of(exp.propinfo.get("proposal"))).replace(os.sep, "/")


class TwinDevice(DeviceMixinBase):
    """Common parameters: server address and name of the device in the twin."""
    parameters = {
        "twinurl": Param("URL of the twin server", type=str, default="http://127.0.0.1:8765"),
        "twindevice": Param("name of the device in the twin", type=str, mandatory=True),
    }

    def _twin_value(self):
        return _request(self.twinurl, "/status", timeout=10)["devices"][self.twindevice]

    def _twin_move(self, value):
        _request(self.twinurl, "/move", {self.twindevice: value}, timeout=60)


class TwinMotor(TwinDevice, HasLimits, Moveable):
    """A numeric device of the twin (e.g. stage_x in m, stage_rot in degrees). Virtual motors arrive at once."""
    parameters = {"scale": Param("factor from NICOS units to twin units (e.g. 1e-3: mm -> m)", type=float, default=1.0)}
    parameter_overrides = {"unit": Override(mandatory=False, default="mm")}
    valuetype = float

    def doRead(self, maxage=0):
        return float(self._twin_value()) / self.scale

    def doStart(self, target):
        self._twin_move(float(target) * self.scale)

    def doStatus(self, maxage=0):
        return status.OK, ""


class TwinSwitch(TwinDevice, Moveable):
    """A device of the twin with a list of allowed values (e.g. shutter: open/closed; choppers: wfm/natural/white).
    mapping: NICOS value -> twin value, when the ESS name of a value differs (e.g. "Open" -> "open")."""
    parameters = {"states": Param("allowed values", type=list, mandatory=True),
                  "mapping": Param("NICOS value -> value in the twin", type=dict, default={})}
    parameter_overrides = {"unit": Override(mandatory=False, default="")}
    valuetype = anytype

    def doIsAllowed(self, target):
        for s in self.states:
            if target == s or (isinstance(s, float) and isinstance(target, (int, float))
                               and abs(float(target) - s) < 1e-9):
                return True, ""
        return False, f"allowed values: {self.states}"

    def doStart(self, target):
        for s in self.states:          # send the canonical value (e.g. 0.3 for 0.30)
            if isinstance(s, float) and isinstance(target, (int, float)) and abs(float(target) - s) < 1e-9:
                target = s
        self._twin_move(self.mapping.get(target, target))

    def doRead(self, maxage=0):
        v = self._twin_value()
        for k, tv in self.mapping.items():
            if tv == v:
                return k
        return v

    def doStatus(self, maxage=0):
        return status.OK, ""


class TwinSampleChanger(TwinSwitch):
    """The sample changer: its list of samples comes from the twin (built-in samples, then the student's own samples
    of the current proposal, made with the sample builder), so a new sample can be mounted at once."""
    parameter_overrides = {"states": Override(mandatory=False, default=[])}
    parameters = {
        "empty": Param("the position of the sample changer with nothing in the beam", type=str, default="none"),
    }

    def _sync(self):
        exp = session.experiment
        if exp and exp.propinfo.get("proposal"):
            try:
                _request(self.twinurl, "/folder", {"folder": proposal_folder()}, timeout=30)
            except InvalidValueError:
                pass
        return list(_request(self.twinurl, "/devices", timeout=30)[self.twindevice]["choices"] or [])

    def doIsAllowed(self, target):
        names = self._sync()
        if target in names:
            return True, ""
        return False, (f"samples available: {names} (your own samples: the sample builder, button of your starter "
                       "notebook, saved with the proposal applied in the Experiment panel)")

    def doStart(self, target):
        self._twin_move(target)
        try:                               # the sample of the experiment (Sample panel of the ESS GUI, file metadata)
            session.experiment.sample.samplename = str(target)
        except Exception:                  # noqa: BLE001 (no sample device in this setup)
            pass


class TwinReadable(TwinDevice, Readable):
    """A read-only value of the twin that follows from the settings (e.g. speed and delay of a chopper, set by the
    chopper mode), as the readback devices of the real instrument. read() always asks the twin (a value kept in the
    NICOS cache would lag behind a change of configuration); the poller refreshes the cache every 2 s for the device
    list of the GUI (maxage 5 s, set in the setups: NICOS keeps parameters in its cache between sessions)."""
    parameter_overrides = {"unit": Override(mandatory=False, default=""),
                           "maxage": Override(default=5),
                           "pollinterval": Override(default=2)}
    valuetype = anytype

    def read(self, maxage=None):
        # NICOS keeps the parameters (maxage included) in its cache between sessions: force a fresh read here
        return Readable.read(self, 0)

    def doRead(self, maxage=0):
        return _request(self.twinurl, "/status", timeout=10)["readings"][self.twindevice]

    def doStatus(self, maxage=0):
        return status.OK, ""


class TwinDetector(TwinDevice, Measurable):
    """The detector of the twin. Preset: t (seconds). Values: number of counts and file number. Array: the detector
    image (sent to the live-view panel by the LiveViewSink). The file title is the experiment title (as at ESS).

    stream = True (live data, as at ESS): in prepare, the twin computes the measurement and writes the file, then waits;
    in start, it streams the neutrons to Kafka in real time (one message per source pulse, 14 per second), while
    just-bin-it (detector "jbi", started by the same count) histograms them for the live display. The count lasts
    t seconds of real time, like on the instrument."""
    parameter_overrides = {"twindevice": Override(mandatory=False, default="detector")}
    parameters = {
        "imageshape": Param("(rows, columns) of the detector image", type=tuple, default=(128, 128)),
        "lastfile": Param("last data file written by the twin", type=str, default="", settable=True, internal=True),
        "stream": Param("stream the neutrons to Kafka during the count (live data)", type=bool, default=False,
                        settable=True),
    }

    def doInit(self, mode):
        self._preset = {"t": 1.0}
        self._thread = None
        self._result = None
        self._error = None
        self._preparing = False
        self._streaming = False

    def presetInfo(self):
        return {"t"}

    def doSetPreset(self, **preset):
        if "t" in preset:
            self._preset["t"] = float(preset["t"])

    def _launch(self, extra):
        self._result, self._error = None, None
        exp = session.experiment
        if not exp.propinfo.get("proposal"):          # as the ESS file-writer
            raise NicosError(self, "cannot start writing as proposal number not set: "
                                   "NewExperiment(<number>, '<title>') or the Experiment panel")
        args = dict({"t": self._preset["t"], "title": exp.title, "image": True, "folder": proposal_folder()}, **extra)

        def work():
            try:
                self._result = _request(self.twinurl, "/count", args)
            except Exception as e:      # reported by doStatus / doRead
                self._error = e
        self._thread = threading.Thread(target=work, daemon=True)
        self._thread.start()

    def _live(self):
        """Stream only when just-bin-it is one of the detectors of the count (setup live loaded)."""
        return (self.stream and _EssJustBinItDetector is not None
                and any(isinstance(d, _EssJustBinItDetector) for d in session.experiment.detectors))

    @staticmethod
    def _livedata():
        """The live reduction of ESS counts with the twin (setup livedata: the LiveDataCollector of the ESS fork)."""
        return any(type(d).__name__ == "LiveDataCollector" for d in session.experiment.detectors)

    def doPrepare(self):
        jbi = self._live()
        self._streaming = jbi or self._livedata()
        if self._streaming:             # compute now; the neutrons are sent from the start of the count (doStart), so
            self._preparing = True      # that the live displays and their timers see the whole measurement
            self._launch({"stream": jbi, "hold": True})

    def doStart(self):
        if not self._streaming:
            self._launch({})
            return
        while self._preparing and self._thread.is_alive() and not self._ready():
            session.delay(0.2)
        self._preparing = False
        if self._error is None and self._thread.is_alive():
            _request(self.twinurl, "/go", {}, timeout=10)

    def _ready(self):
        try:
            return bool(_request(self.twinurl, "/status", timeout=10).get("ready"))
        except Exception:
            return False

    def doStatus(self, maxage=0):
        if self._error is not None:
            return status.ERROR, str(self._error)
        if self._thread is not None and self._thread.is_alive():
            if self._preparing:
                if self._ready():
                    return status.OK, "measurement computed, ready to stream"
                return status.BUSY, f"computing the measurement ({self._preset['t']:g} s)"
            return status.BUSY, (f"counting {self._preset['t']:g} s (streaming live)" if self._streaming
                                 else f"counting {self._preset['t']:g} s (simulation running)")
        return status.OK, "idle"

    def doIsCompleted(self):
        if self._preparing:             # after prepare, NICOS waits for isCompleted before starting the count
            return self._error is not None or not self._thread.is_alive() or self._ready()
        return self._thread is None or not self._thread.is_alive()

    def doFinish(self):
        if self._thread is not None:
            self._thread.join()
        if self._error is not None:
            raise NicosError(self, str(self._error))
        if self._result:
            self._setROParam("lastfile", self._result["file"])
            self.log.info("file written: %s", self._result["file"])

    def doStop(self):
        if self._streaming and self._thread is not None and self._thread.is_alive():
            _request(self.twinurl, "/stop", {}, timeout=10)      # ends the stream (the file is already written)
        else:
            self.log.warning("a count of the twin cannot be interrupted; waiting for it to finish")
        self.doFinish()

    def valueInfo(self):
        return (Value("counts", type="counter", fmtstr="%d", unit="cts"),
                Value("file", type="other", fmtstr="%d", unit=""))

    def doRead(self, maxage=0):
        if not self._result:
            return [0, 0]
        return [int(self._result.get("n_counts") or 0), int(self._result.get("number") or 0)]

    def arrayInfo(self):
        return (ArrayDesc("image", shape=tuple(self.imageshape), dtype=np.uint32),)

    def doReadArrays(self, quality):
        if not self._result or "image" not in self._result:
            return [np.zeros(tuple(self.imageshape), dtype=np.uint32)]
        return [np.asarray(self._result["image"], dtype=np.uint32)]


try:        # live data (Kafka): needs confluent-kafka, ess-streaming-data-types, keyring (optional for the twin)
    from nicos_ess.devices.datasources.just_bin_it import JustBinItDetector as _EssJustBinItDetector,         JustBinItImage as _EssJustBinItImage
    from nicos_ess.devices.kafka.consumer import KafkaConsumer as _KafkaConsumer
except Exception:
    _EssJustBinItDetector = _EssJustBinItImage = _KafkaConsumer = None


def _consumer_alive(consumer, topic, timeout=3):
    """True if a Kafka consumer of NICOS still gets the metadata of its topic. After a hiccup of the broker (the
    computer put to sleep, or very busy: "heartbeat ... REQUEST_TIMED_OUT" in kafka.log), a consumer could stay
    broken ("Broker transport failure") while Kafka itself was fine again: every count then failed with
    "could not obtain metadata for topic ..." until NICOS was restarted (2026-11-12)."""
    try:
        consumer._consumer.list_topics(topic, timeout=timeout)
        return True
    except Exception:              # noqa: BLE001
        return False

if _EssJustBinItImage is not None:
    class TwinJustBinItImage(_EssJustBinItImage):
        """The live image of the ESS NICOS (a histogram of just-bin-it), whose Kafka consumer is made again if it no
        longer reaches the broker (see _consumer_alive): the count goes on instead of failing."""

        def doPrepare(self):
            if self._consumer is not None and not _consumer_alive(self._consumer, self.hist_topic):
                self.log.warning("connection to Kafka lost (computer asleep or busy?): reconnecting")
                try:
                    self._consumer.close()
                except Exception:      # noqa: BLE001
                    pass
                self._consumer = _KafkaConsumer.create(self.brokers)
            _EssJustBinItImage.doPrepare(self)

if _EssJustBinItDetector is not None:
    class TwinJustBinItDetector(_EssJustBinItDetector):
        """The just-bin-it detector of the ESS NICOS, with an explicit time window for the histograms: from 0.5 s before
        the count to 0.5 s after its end, instead of "interval" (just-bin-it would start it when it reads the command,
        a little after the twin has started streaming, and lose the first pulses). The twin keeps streaming empty pulses
        for a moment after the measurement, as a real detector streams all the time, so just-bin-it sees the end."""

        def doPrepare(self):
            # its consumer of the responses of just-bin-it made again if it no longer reaches the broker (as above)
            if not _consumer_alive(self._response_consumer, self.response_topic):
                self.log.warning("connection to Kafka lost (computer asleep or busy?): reconnecting")
                try:
                    self._response_consumer.close()
                except Exception:      # noqa: BLE001
                    pass
                self._response_consumer = _KafkaConsumer.create(self.brokers)
                self._response_consumer.subscribe(self.response_topic)
            _EssJustBinItDetector.doPrepare(self)

        def _create_config(self, interval, identifier):
            config = super()._create_config(interval, identifier)
            if interval:
                now_ms = int(time.time() * 1000)
                config.pop("interval", None)
                config["start"] = now_ms - 500
                config["stop"] = now_ms + int(interval * 1000) + 500
            return config


def _ess_sample(s):
    """A sample dict as the ESS fork of NICOS keeps it ("samplename"); the MLZ version of the ESS panels saved "name"."""
    s = dict(s)
    if "samplename" not in s and "name" in s:
        s["samplename"] = s.pop("name")
    return s


class TwinSample(EssSample):
    """The ESS sample device, reading the samples that the NICOS of MLZ saved before 2026-11-30.

    The ESS fork of NICOS keeps each sample as a dict with the key "samplename" (its Samples and Experiment panels
    read it); the MLZ version of the ESS panels saved "name". A cache written by the older twin broke the Samples panel
    (KeyError: 'samplename'): the samples are given renamed (samples_ess), and saved renamed once the device can write
    (master mode: the daemon switches to it after creating the devices)."""

    def samples_ess(self):
        old = self.samples or {}
        new = {k: _ess_sample(s) for k, s in old.items()}
        if new != old and self._mode == MASTER:
            try:
                self._setROParam("samples", new)
                self.log.info("samples of an older version of the twin renamed for the ESS NICOS")
            except Exception:                     # noqa: BLE001 (read-only moment: given renamed anyway)
                pass
        return new


class TwinExperiment(EssExperiment):
    """ESS experiment (proposal number, title, users, samples; data in <dataroot>/<instrument>/<proposal>/raw, as the ESS fork of NICOS),
    without the "current" symlinks (not allowed for ordinary users on Windows).
    Proposals: as at ESS, from the twin's user office (user_office.py, written to the proposal cache cache_filepath
    by start_nicos.py): "Find my proposal" in the Experiment tab lists the proposals of the exercises and the student's own (free
    beamtimes, imported proposals) and fills in the number, title, users and samples. On a new proposal, its first
    sample changer is emptied: mounting the sample is the first step of the experiment; the samples of the proposal
    are listed, and a proposal without any sample is reported as an error. With start_nicos.py --no-proposals,
    any number can be typed in, as when the proposal system is unreachable at ESS. NewExperiment in a script accepts
    any number in both cases, as at ESS."""

    def doInit(self, mode):
        if os.environ.get("TWIN_PROPOSALS", "1") != "0" and os.path.isfile(self.cache_filepath):
            EssExperiment.doInit(self, mode)
            return
        Experiment.doInit(self, mode)
        self._yuos_client = None

    def new(self, proposal, title=None, localcontact=None, user=None, **kwds):
        EssExperiment.new(self, proposal, title, localcontact, user, **kwds)
        if self._yuos_client is None:
            return
        # a new experiment starts with nothing in the beam: the sample of the previous one is taken off, and
        # mounting the sample of this proposal is the student's first step (nothing is mounted for them)
        try:
            found = [p for p in self._yuos_client.all_proposals() if str(p.id) == str(proposal)]
            names = [s.name for s in found[0].samples] if found else []
            changer = session.getDevice("sample_holder")
        except Exception:                  # noqa: BLE001 (no proposal, or no sample changer in this setup)
            return
        try:
            if changer.read(0) != changer.empty:
                changer.maw(changer.empty)
        except Exception as e:             # noqa: BLE001
            self.log.warning("the sample changer could not be emptied: %s", e)
        if not names:
            self.log.error("proposal %s has no sample: nothing can be measured. Describe your sample in the proposal "
                           "(the sample builder, button of your starter notebook, with its short name), then apply "
                           "the proposal again.", proposal)
            return
        ready = [n for n in names if changer.isAllowed(n)[0]]
        self.log.info("proposal %s: nothing is mounted yet. Its sample%s: %s. First step: mount it, "
                      "move(sample_holder, '%s')", proposal, "s" if len(names) > 1 else "", ", ".join(names),
                      (ready or names)[0])
        missing = [n for n in names if n not in ready]
        if missing:
            self.log.warning("not on the sample changer yet: %s; build %s with the sample builder (same short "
                             "name)", ", ".join(missing), "them" if len(missing) > 1 else "it")

    def get_samples(self):
        """The samples, as the ESS fork keeps them ("samplename"; older caches renamed: TwinSample)."""
        conv = getattr(self.sample, "samples_ess", None)
        return list(conv().values()) if conv else [_ess_sample(x) for x in self.sample.samples.values()]

    def _canQueryProposals(self):
        return self._yuos_client is not None

    # the local contact of every proposal of the twin (the proposal cache of ESS, read by yuos_query, carries none:
    # EssExperiment gives an empty list, and "Apply" in the Experiment tab then failed with "localcontacts must be a
    # non-empty string!", the empty table of local contacts being sent as Exp.update(localcontacts=[]))
    LOCAL_CONTACT = {"name": "ACCESS teacher", "email": "", "affiliation": "ACCESS course"}

    def _queryProposals(self, proposal=None, kwds=None):
        results = EssExperiment._queryProposals(self, proposal, kwds)
        for r in results:
            if not r.get("localcontacts"):
                r["localcontacts"] = [dict(self.LOCAL_CONTACT)]
        return results

    def update(self, title=None, users=None, localcontacts=None):
        if localcontacts is not None and not localcontacts:      # an empty table: no change (not an error)
            localcontacts = None
        EssExperiment.update(self, title, users, localcontacts)

    @property
    def scriptpath(self):
        """Folder of the user's scripts (default folder of Open/Save in the Scripting tab):
        <dataroot>/<instrument>/<proposal>/scripts, next to raw/. (The generic value, based on the
        proposalpath parameter that EssExperiment does not update, is a stale relative path.)"""
        proposal = self.propinfo.get("proposal") or self.proposal or "0"
        folder = os.path.join(self.dataroot, os.path.dirname(self.proposalpath_of(str(proposal))), "scripts")
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError:
            pass
        return folder.replace(os.sep, "/")

    @property
    def proposalsymlink(self):
        return ""

    @property
    def samplesymlink(self):
        return ""

# Kafka in the twins: the broker, the detector stream, the device values

At ESS the data of an instrument travel on **Kafka** (a data-streaming system): the detectors (through the Event
Formation Unit) publish their neutrons, the EPICS forwarder the values of the devices, and the ESS file-writer,
just-bin-it and the live data reduction (esslivedata) read them. The twin uses the same messages (the ESS flatbuffer
schemas, package `ess-streaming-data-types`) on the same topics. This folder holds the three small pieces that the
other layers build on. Overview of the whole chain: [../INTEGRATION.md](../INTEGRATION.md).

| File | What it does |
|---|---|
| `start_kafka.py` | starts a local Kafka broker (one node, KRaft mode, no ZooKeeper), listening on 127.0.0.1 only; creates the topics of an instrument |
| `streamer.py` | streams the neutrons of a twin measurement, pulse by pulse and in real time: one **ev44** message per source pulse |
| `forwarder.py` | a stand-in for the EPICS forwarder: the values of the twin's devices as **f144** messages (used only without the EPICS layer) |

## The broker (`start_kafka.py`)

```
python kafka/start_kafka.py                # foreground; Ctrl+C stops it
python kafka/start_kafka.py --check        # only checks that a broker answers on localhost:9092
python kafka/start_kafka.py --topics odin  # creates the topics of an instrument (broker running)
```

* Apache Kafka 3.9.1 (Scala 2.13) and Java 17 or later. `KAFKA_HOME` (default `~/McStas_runs/kafka_2.13-3.9.1`) and
  `JAVA_HOME` (default: the conda environment `kafka`, `conda create -n kafka -c conda-forge openjdk=21`). In the
  container image both are installed (the archive is checked against its SHA-512).
* On Windows the `.bat` scripts of Kafka build a command line too long for the classpath; the broker is started with
  Java directly and a wildcard classpath.
* The cluster id is random, in the Kafka format; it is passed as `--cluster-id=<id>` because an id starting with `-`
  was once taken for an option.
* The topics are created with **one partition each**: just-bin-it needs single-partition topics and waits for its
  command topic to exist. The file-writer also needs every topic of a job to exist before the job starts
  (`filewriter/twin_filewriter.py`, `ensure_topics`).
* Data go to `<TWIN_RUN_ROOT>/kafka/` and are kept 2 hours on Linux (the detector stream is large: ODIN sends about
  0.5 to 2.5 million neutrons per second, and the files are written from it at once). On Windows time-based deletion is
  off (`log.retention.ms=-1`, `RETENTION` in `start_kafka.py`).
* Messages up to 16 MB must be accepted: one pulse of ODIN neutrons is about 5 MB.

The NICOS launcher starts the broker when a layer needs it: `python nicos/start_nicos.py --live`, `--filewriter`,
`--livedata`, `--epics`, `--efu` or `--ess` ([../nicos/README.md](../nicos/README.md)).

## The detector stream (`streamer.py`, ev44)

After the twin has computed a measurement (see "Live data" in [../INTEGRATION.md](../INTEGRATION.md)), its neutrons
are replayed at **14 pulses per second, in real time**: one ev44 message per source pulse, with

* `source_name`: the detector (for the file-writer and esslivedata, the source name of the real file, e.g.
  `timepix3` for ODIN);
* `reference_time`: the time of the pulse [ns since 1970];
* `time_of_flight`: for each neutron, the time since that pulse [whole ns, int32]: in the file, `event_time_offset`;
* `pixel_id`: the pixel numbers of the real instrument.

Each neutron is stamped with the **last pulse before its arrival**, as by a real detector: the times stay between 0 and
71.4 ms, and slow neutrons are "wrapped" (see [../INTEGRATION.md](../INTEGRATION.md), "Frame wrapping").

For the live display just-bin-it reads a lighter stream: ODIN groups its 4096 × 4096 pixels in superpixels
(128 × 128), and LoKI streams a random sample of its neutrons (at most 100 000 per second). The ESS file-writer and
esslivedata receive the full messages built by `filewriter/twin_filewriter.py` (`count_messages`, the same ev44 per
pulse, for every detector bank and monitor), or, with the EFU, the raw readout of the detector over UDP
([../efu/README.md](../efu/README.md)).

After a count the twin keeps sending **empty pulses** (1.5 to 2 s), as a real detector streams all the time:
just-bin-it and esslivedata close a time window only when a later pulse arrives (without them the last pulse of a count
was missed). Before the first count it publishes one empty pulse (just-bin-it fails on an empty topic).

## The device values (`forwarder.py`, f144)

Without the EPICS layer, the twin server publishes the value of each device as the ESS forwarder would: one f144
message per device and per change, with the time of the change (`TWIN_FORWARD=1`, topic `<instrument>_devices`).
Numbers go as float64, devices with a list of choices as the index of their value (int32, as an EPICS enum); text is not
sent (f144 has no strings). For the file-writer the twin publishes the values under the real PV names and topics of
the instrument (`twin_filewriter.snapshot_messages`, [../filewriter/README.md](../filewriter/README.md)). With
`--epics` the real ESS forwarder takes over from both ([../epics/README.md](../epics/README.md)).

## Tests

`container/smoke_test.py` (GitHub Actions, in the app image) starts the broker, creates the topics, streams a count and
checks that the histograms of just-bin-it hold every streamed neutron; the file-writer, EPICS, EFU and esslivedata
tests run on the same broker.

description = 'The livedata interface for odin: NICOS reads the detector image reduced live by esslivedata, as at ESS.'

# Copy of nicos_ess/odin/setups/livedata.py of the ESS fork of NICOS (commit dc46376), the setup of the real ODIN:
# esslivedata (scipp) reduces the neutrons live and publishes "derived devices" for NICOS on odin_livedata_nicos_data
# (its device contract: src/ess/livedata/config/instruments/odin/device_contract.yaml, release 26.11.0); the
# LiveDataCollector of ESS reads them, resets the workflows at the start of each count, and shows them in the panel
# "Live Data Panel" of the ESS GUI. At ESS this setup REPLACES just-bin-it on ODIN ("excludes"); the twin's just-bin-it
# setup is called "live". Started by python nicos/start_nicos.py --instrument odin --livedata, which also starts the
# workflows behind the channels (at ESS the instrument team keeps them running from the dashboard).
# Differences with the ESS setup:
#   * the brokers: the Kafka broker of the twin on this computer;
#   * no channels for beam monitors 1 and 2: the twin's ODIN has no beam monitor (the real ODIN file its files are made
#     from has none), so they would only report "no data" at every count.
excludes = ['live']

BROKERS = ['127.0.0.1:9092']

devices = dict(
    timepix3_image=device(
        'nicos_ess.devices.datasources.livedata.DataChannel',
        description='Accumulated detector image of the Timepix3',
        device_name='timepix3_image',
        source_name='timepix3',
        workflow_id='odin/odin_detector_xy/1',
        type='counter',
    ),
    livedata_collector=device(
        'nicos_ess.devices.datasources.livedata.LiveDataCollector',
        description='The odin livedata collector',
        brokers=BROKERS,
        data_topics=['odin_livedata_nicos_data'],
        commands_topic='odin_livedata_commands',
        status_topics=['odin_livedata_heartbeat'],
        others=['timepix3_image'],
        timers=['timer'],
    ),
    timer=device(
        'nicos_ess.devices.timer.TimerChannel',
        description='Timer',
        fmtstr='%.2f',
        unit='s',
    ),
)

startupcode = '''
SetDetectors(livedata_collector, det)
printinfo("Live data on (esslivedata): during a count the reduced detector image fills up (tab Live Data Panel).")
'''

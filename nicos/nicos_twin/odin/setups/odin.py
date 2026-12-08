import os

description = 'ODIN digital twin: devices (each one relays its orders to the twin server)'
group = 'basic'

includes = ['system', 'choppers']

URL = 'http://127.0.0.1:8765'

devices = dict(
    source_power = device('nicos_twin.devices.TwinReadable',
        description = 'power of the ESS source (read-only: the accelerator delivers it; in the twin, the teacher or '
                      'the setting of the app)',
        twinurl = URL, twindevice = 'source_power', unit = 'MW',
    ),
    choppers = device('nicos_twin.devices.TwinSwitch',
        description = 'chopper mode: wfm (wavelength frame multiplication), natural (band-pass + T0)',
        twinurl = URL, twindevice = 'choppers', states = ['wfm', 'natural'],
    ),
    wfm_delta = device('nicos_twin.devices.TwinSwitch',
        description = 'separation of the two WFM discs: smaller = better resolution, less flux',
        twinurl = URL, twindevice = 'wfm_delta', states = [0.1, 0.2, 0.3], unit = 'm',
    ),
    shutter = device('nicos_twin.devices.TwinSwitch',
        description = 'experiment shutter, just upstream of the sample',
        twinurl = URL, twindevice = 'shutter', states = ['open', 'closed'],
    ),
    pinhole = device('nicos_twin.devices.TwinSwitch',
        description = 'side D of the square pinhole at 50 m (L = 10.5 m to the sample at position 1, 14 m at position 2)',
        twinurl = URL, twindevice = 'pinhole', states = [0.01, 0.02, 0.03, 0.04], unit = 'm',
    ),
    position = device('nicos_twin.devices.TwinSwitch',
        description = 'measuring position: sample stage and camera box at 60.5 m (1: L = 10.5 m) or 64 m (2: L = 14 m)',
        twinurl = URL, twindevice = 'position', states = [1, 2],
    ),
    lens = device('nicos_twin.devices.TwinSwitch',
        description = 'camera lens: zoom (14 mm field, fine pixels) or full (10 cm field at position 1, 20 cm at position 2)',
        twinurl = URL, twindevice = 'lens', states = ['zoom', 'full'],
    ),
    diffuser = device('nicos_twin.devices.TwinSwitch',
        description = 'graphite diffuser after the pinhole',
        twinurl = URL, twindevice = 'diffuser', states = ['in', 'out'],
    ),
    detector_distance = device('nicos_twin.devices.TwinMotor',
        description = 'distance from the sample (rotation axis) to the scintillator of the cameras: closer = less '
                      'geometric blur (l·D/L); leave room for the sample to turn',
        twinurl = URL, twindevice = 'detector_distance', unit = 'mm', scale = 1e-3, abslimits = (5, 100),
    ),
    stage_x = device('nicos_twin.devices.TwinMotor',
        description = 'horizontal sample translation (out of the beam: 500 mm)',
        twinurl = URL, twindevice = 'stage_x', unit = 'mm', scale = 1e-3, abslimits = (-500, 500),
    ),
    stage_rot = device('nicos_twin.devices.TwinMotor',
        description = 'sample rotation about the vertical axis',
        twinurl = URL, twindevice = 'stage_rot', unit = 'deg', scale = 1.0, abslimits = (-180, 180),
    ),
    load = device('nicos_twin.devices.TwinMotor',
        description = 'tensile force of the load frame on the sample (samples with a load frame: steel_tensile)',
        twinurl = URL, twindevice = 'load', unit = 'kN', scale = 1.0, abslimits = (0, 50),
    ),
    cycle_time = device('nicos_twin.devices.TwinMotor',
        description = 'battery cycler: hours since the start of the charge cycle (operando samples: battery_graphite)',
        twinurl = URL, twindevice = 'cycle_time', unit = 'h', scale = 1.0, abslimits = (0, 55),
    ),
    polarizer = device('nicos_twin.devices.TwinSwitch',
        description = 'polarized imaging: polarizer before the sample and analyzer after it, in or out of the beam',
        twinurl = URL, twindevice = 'polarizer', states = ['out', 'in'],
    ),
    spin_in = device('nicos_twin.devices.TwinSwitch',
        description = 'direction of the spin arriving at the sample (x horizontal, y vertical, z along the beam)',
        twinurl = URL, twindevice = 'spin_in', states = ['+x', '-x', '+y', '-y', '+z', '-z'],
    ),
    spin_out = device('nicos_twin.devices.TwinSwitch',
        description = 'the analyzer passes the neutrons whose spin is along +spin_out after the sample',
        twinurl = URL, twindevice = 'spin_out', states = ['x', 'y', 'z'],
    ),
    sample_holder = device('nicos_twin.devices.TwinSampleChanger',
        description = 'sample mounted on the stage: built-in samples and your own (sample builder); sample_info()',
        twinurl = URL, twindevice = 'sample',
    ),
    det = device('nicos_twin.devices.TwinDetector',
        description = 'Timepix3 imaging detector of the twin (field of view set by the lens: 14 mm, 10 or 20 cm); preset: t in seconds',
        twinurl = URL,
    ),
)

# With the EPICS layer (start_nicos.py --epics), the sample stage is driven as at ESS, through the EPICS motor records
# of the real instrument: its devices are then in the setup 'sample_stage' (loaded by the startup code once NICOS is
# in master mode, as a setup chosen in the Setup panel at ESS)
if os.environ.get('TWIN_EPICS') == '1':
    del devices['stage_x'], devices['stage_rot']

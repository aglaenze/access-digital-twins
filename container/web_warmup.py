"""Prepares the online version before the first student (container/start.sh web): the beam of the setting used by
the guided pages (WFM, discs 0.30 m apart, pinhole 30 mm, diffuser in; and the natural mode of the camera images of
exercise 1) is simulated once (McStas, a few minutes) and kept, so that the first count of a student starts at once."""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "odin")]
from odin_virtual import VirtualOdin  # noqa: E402

t = time.time()
odin = VirtualOdin(session="_warmup")
odin.move(choppers="wfm", wfm_delta=0.30, pinhole=0.03, diffuser="in", shutter="open", stage_x=0.5)
odin.count(2, title="warm-up", write=False)
odin.move(choppers="natural")
odin.camera(1, title="warm-up", write=False)
# the meteorite in modules (odin/experiments/meteorite_water, since 2026-12-04 the only version of this request): natural
# mode, the camera 5 cm behind the sample (the default), the meteorite; Timepix3 counts with the 10 mm pinhole (module
# 3), then the tomography with the high-resolution setup (10 mm pinhole, 30 angles, 512 pixels: module 4). Without this,
# the first count of each student would prepare this beam itself (minutes), and the first tomography would compute
# the thickness maps of the meteorite at each angle (kept on disk for all the students).
odin.move(choppers="natural", pinhole=0.01, sample="meteorite_nwa7034", stage_x=0.0)
odin.count(1, title="warm-up", write=False)
for a in range(0, 180, 6):
    odin.move(stage_rot=float(a))
    odin.camera(1, title="warm-up", write=False, pixels=512)
odin.move(stage_rot=0.0)
# module 1, "Build your camera" (2026-12-08): the student may choose any of the four pinholes, and the true values of
# the page measure the open beam of each (kit.truth): the beam of each pinhole in the natural mode, prepared once
for d in (0.01, 0.02, 0.03, 0.04):
    odin.move(pinhole=d, stage_x=0.5)
    odin.camera(1, title="warm-up", write=False)
    odin.move(stage_x=0.0)
    odin.camera(1, title="warm-up", write=False, pixels=512)
print(f"online version ready (beam prepared in {time.time() - t:.0f} s)")

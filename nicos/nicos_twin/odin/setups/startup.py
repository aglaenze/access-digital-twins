description = 'NICOS startup setup'
group = 'lowlevel'

# At ESS the startup setup stays empty and the instrument setups are chosen in the "Setup" panel. The twin loads
# its basic setup at once (all the devices of the twin), so that a first session needs no setup choice.
includes = ['odin']

startupcode = '''
from nicos.core import SIMULATION
if Exp._mode != SIMULATION:
    try:
        SetMode('master')
        SetDetectors(det)
        import os
        if os.environ.get('TWIN_EPICS') == '1':     # the sample stage through its EPICS motor records
            AddSetup('sample_stage')
    except Exception as err:
        printwarning('could not prepare the session: %s' % err)
printinfo("============================================================")
printinfo("ODIN digital twin (ESS neutron imaging).")
printinfo("Devices: choppers, wfm_delta, shutter, pinhole, diffuser, detector_distance, stage_x, stage_rot, load, cycle_time, polarizer, spin_in, spin_out, sample_holder, det.")
printinfo("Integrating camera (radiography, tomography; natural mode): radiograph(t, title), tomography(t, step)")
printinfo("Timepix3 in histogram mode (long exposures, counts per wavelength): tof_histogram(t, title)")
printinfo("Polarized imaging: move(polarizer, 'in', spin_in, '+y', spin_out, 'y'); polarimetry(t, title), polarization_matrix(t, title)")
printinfo("1. Your proposal:    tab Experiment, Find my proposal, choose it, Apply   (script: NewExperiment(1234, 'title'))")
printinfo("2. Measure:          move(shutter, 'open', stage_x, 500)")
printinfo("                     with nexusfile_open('open beam'):")
printinfo("                         count(t=10)")
printinfo("Files: <dataroot>/odin/<proposal>/raw/  (see Exp.proposalpath)")
printinfo("============================================================")
'''

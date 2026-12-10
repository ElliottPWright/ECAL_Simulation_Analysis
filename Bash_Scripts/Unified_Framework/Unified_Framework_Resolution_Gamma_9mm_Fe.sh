#!/bin/bash
set -euo pipefail

echo "===== SHiP Aegir simulation starting ====="

PROCESS="$1"

# Energy array
MOMENTA=(1 3 5 7 10 15 20 30 50 100)

MOMENTUM="${MOMENTA[$PROCESS]}"

# Aegir project directory
PROJECT="/afs/cern.ch/user/e/elwright/SHiP_Work/aegir"

# HTCondor job working directory
WORK_DIR="${_CONDOR_SCRATCH_DIR:-$PWD}"

# Use a separate workflow copy for this job
WORKFLOW_FILE="$WORK_DIR/tutorial_muon_gun.jsonnet"
cp "$PROJECT/workflows/tutorial_muon_gun.jsonnet" "$WORKFLOW_FILE"

# Remove environment settings from previous manual module setup
unset LD_LIBRARY_PATH
unset ROOTSYS
unset ROOT_INCLUDE_PATH
unset PHLEX_PLUGIN_PATH

# Configure the workflow
sed -i "s|db_file: '/afs/cern.ch/user/e/elwright/SHiP_Work/outputs/calorimeter.db',|db_file: '/afs/cern.ch/user/e/elwright/SHiP_Work/outputs/calorimeter_9mm_Fe.db',|" "$WORKFLOW_FILE"
sed -i "s|^.*local n_events.*$|local n_events = 10000;|" "$WORKFLOW_FILE"
sed -i "s|^.*local pdg.*$|local pdg = 22;|" "$WORKFLOW_FILE"
sed -i "s|^.*local momentum.*$|local momentum = ${MOMENTUM};|" "$WORKFLOW_FILE"

sed -i "s|^.*local offset_x.*$|local offset_x = -1105.0;|" "$WORKFLOW_FILE"
sed -i "s|^.*local offset_y.*$|local offset_y = 2185.0;|" "$WORKFLOW_FILE"
sed -i "s|^.*local offset_z.*$|local offset_z = -1300.0;|" "$WORKFLOW_FILE"

OUTPUT_FILE="/eos/experiment/ship/user/Mainz_Sim_Data/ewrightl/Unified_Framework/sim_runs_ECAL_Resolution/run_ECAL_Resolution_Gamma_9mm_Fe/sim_gamma_${MOMENTUM}GeV_1000mm.root"

sed -i "s|rntuple_file: 'tutorial_muon_beam.root',|rntuple_file: '${OUTPUT_FILE}',|" "$WORKFLOW_FILE"

# Use CERN's Pixi-CVMFS wrapper
PIXI_CVMFS="/cvmfs/ship-nightlies.cern.ch/pixi/pixi-cvmfs"

if [ ! -x "$PIXI_CVMFS" ]; then
    echo "ERROR: Pixi-CVMFS wrapper not found"
    exit 1
fi

cd "$PROJECT"
"$PIXI_CVMFS" phlex -j 4 -c "$WORKFLOW_FILE"

echo "===== Simulation finished ====="
echo "Output: $OUTPUT_FILE"
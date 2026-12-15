#!/bin/bash
set -Eeuo pipefail
set -x
echo "HELLO WORLD"

# Enable command tracing

# Pixi executable from CVMFS
export PATH="/cvmfs/ship-nightlies.cern.ch/pixi/0.72.0-rattlerfs-layers-d5a7568/bin:$PATH"

# Keep Pixi cache on local disk
export PIXI_CACHE_DIR="/tmp/$USER/pixi-cache"
export PIXI_PROJECT_ENVIRONMENT="/tmp/$USER/aegir-pixi-env"

# Directories
SHIP_DIR="$HOME/SHiP_Work/aegir"
ANALYSIS_DIR="$HOME/ECAL_Simulation_Analysis/Python"
PYTHON_SCRIPT="Unified_Framework_MIP_ECAL_Analysis.py"

echo "=========================================="
echo "Starting ECAL simulation analysis"
echo "=========================================="

# Create local Pixi cache
mkdir -p "$PIXI_CACHE_DIR"
mkdir -p "$PIXI_PROJECT_ENVIRONMENT"

# Move into the Aegir project directory
cd "$SHIP_DIR"

echo "Current directory: $(pwd)"
echo "Running analysis inside the Aegir Pixi environment..."

# Run Python directly through Pixi.
# This avoids starting an interactive environment shell.
pixi cvmfs python "$ANALYSIS_DIR/$PYTHON_SCRIPT"

echo "=========================================="
echo "Analysis completed successfully!"
echo "=========================================="
#!/usr/bin/env bash
set -e

export CVMFS_REPOSITORIES=dunedaq.opensciencegrid.org,$CVMFS_REPOSITORIES

source /cvmfs/dunedaq.opensciencegrid.org/tools/dbt/v8.13.1/env.sh
if [ ! -d /work/work-dir ]; then
  dbt-create fddaq-v5.7.1-a9 /work/work-dir
fi

ln -sf /work/dqmtools /work/work-dir/sourcecode

cd /work/work-dir
source env.sh
cd /work

python3 -m venv /work/venv
source /work/venv/bin/activate
pip install -e /work/work-dir/sourcecode/dqmtools

plotly_get_chrome -y

dqm_ui /work/Run


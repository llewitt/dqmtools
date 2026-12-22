#!/usr/bin/env bash
set -e

mount -t cvmfs dunedaq.opensciencegrid.org /cvmfs/dunedaq.opensciencegrid.org/

export CVMFS_REPOSITORIES=dunedaq.opensciencegrid.org,$CVMFS_REPOSITORIES
source /cvmfs/dunedaq.opensciencegrid.org/tools/dbt/v8.13.1/env.sh
if [ ! -d /work/work-dir ]; then
  dbt-create fddaq-v5.7.1-a9 /work/work-dir --quick
fi

ln -sf /work/dqmtools /work/work-dir/sourcecode

cd /work/work-dir
dbt-workarea-env
cd /work

python3 -m venv /work/venv
source /work/venv/bin/activate
pip install -e /work/work-dir/sourcecode/dqmtools

plotly_get_chrome -y

bash

dqm_ui /work/Run /work/Ucl/unix/dune/asztuc/data/np02vd_raw_run042511_0002_df-s02-d1_dw_0_20260205T113324.hdf5.copied


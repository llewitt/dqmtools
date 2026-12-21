# Disclaimer
This repository contains code that is not secure and risks exposing the machine 
running it if not properly isolated. Do not expose the http server to the 
internet! Podman does not provide any meaningful security to the host system. 
Run the code on a machine you trust and use ssh local port forwarding if this is 
a different machine to the one you wish to access the web interface using.

# Quick Start
Instructions assume you have a working `podman` installation and `cvmfs` mounted 
at `/cvmfs`.

## Preflight checks
You can test your `podman` install by running
```
podman run -it alpine echo "Hello world!"
```
if that fails please consult the `podman` documentation.

You can test `cvmfs` by running
```
CVMFS_REPOSITORIES=dunedaq.opensciencegrid.org,$CVMFS_REPOSITORIES ls /cvmfs/dunedaq.opensciencegrid.org/tools/dbt/v8.13.1/env.sh
```
if that fails please consult the `cvmfs` documentation.

## Preparing the Workspace
Create a directory and clone the repo into it. We will also create a directory 
to store images and other artifacts created for the http server.
```
mkdir DqmUi
cd DqmUi
mkdir Run
git clone https://github.com/llewitt/dqmtools.git
```

We assume you lack `podman-compose` so a quick installation guide is provided.
```
python3 -m venv podman_venv
source podman_venv/bin/activate # Just run this command on subsequent uses.
pip install podman_compose
```

Profiling information in pstats format is automatically generated (subject to 
change). To visualise this information run the following, after starting the 
server.
```
source podman_venv/bin/activate
pip install snakeviz gprof2dot
gprof2dot -f pstats <n>.pstats | dot -Tsvg -o <n>.svg
```

## Starting the Server
Execute the following command from the `DqmUi` directory. Press any button to 
quit after starting the server. The server is accesible on `127.0.0.1:8080`.
```
podman compose --file dqmtools/compose.yml run --build --rm dqm_ui bash /work/dqmtools/run.sh
```


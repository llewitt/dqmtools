import os
import threading
import click

@click.command()
@click.argument("output_directory", default = "./")
def main(output_directory):
    os.makedirs(f"{output_directory}", mode=0o775, exist_ok=True)
    os.makedirs(f"{output_directory}/EventDisplays", mode=0o775, exist_ok=True)
    os.makedirs(f"{output_directory}/pds_plots", mode=0o775, exist_ok=True)
    os.makedirs(f"{output_directory}/WIBTests", mode=0o775, exist_ok=True)
    os.makedirs(f"{output_directory}/channels", mode=0o775, exist_ok=True)

    from dqmtools.bin.dqm_display import main as dqm_display
    threading.Thread(
        target = dqm_display.callback,
        daemon = True,
        args = (
            output_directory,
            8080,
            30,
        ),
    ).start()

    from dqmtools.bin.dqm_plotter import main as dqm_plotter
    threading.Thread(
        target = dqm_plotter.callback,
        daemon = True,
        args = (
            "/unix/dune/asztuc/data/np02vd_raw_run042511_0002_df-s02-d1_dw_0_20260205T113324.hdf5.copied",
            f"{output_directory}/EventDisplays",
            1,
            0,
            1,
            "png",
            None,
            None,
        ),
    ).start()

    from dqmtools.bin.dqm_pds import main as dqm_pds
    threading.Thread(
        target = dqm_pds.callback,
        daemon = True,
        args = (
            "/unix/dune/asztuc/data/np02vd_raw_run042511_0002_df-s02-d1_dw_0_20260205T113324.hdf5.copied",
            f"{output_directory}/pds_plots",
            1,
            1,
        ),
    ).start()

    from dqmtools.bin.dqm_wib_tests import main as dqm_wib_tests
    threading.Thread(
        target = dqm_wib_tests.callback,
        daemon = True,
        args = (
            ["/unix/dune/asztuc/data/np02vd_raw_run042511_0002_df-s02-d1_dw_0_20260205T113324.hdf5.copied"],
            f"{output_directory}/WIBTests",
            1,
            1,
            1,
            False,
            'png',
        ),
    ).start()

    from dqmtools.bin.dqm_analyzer import main as dqm_analyzer
    threading.Thread(
        target = dqm_analyzer.callback,
        daemon = True,
        args = (
            ["/unix/dune/asztuc/data/np02vd_raw_run042511_0002_df-s02-d1_dw_0_20260205T113324.hdf5.copied"],
            1,
            1,
            False,
            True,
            False,
            False,
            True,
            f"{output_directory}/channels",
        ),
    ).start()

    threading.Thread(
        target = dqm_analyzer.callback,
        daemon = True,
        args = (
            ["/unix/dune/asztuc/data/np02vd_raw_run042511_0002_df-s02-d1_dw_0_20260205T113324.hdf5.copied"],
            1,
            1,
            False,
            True,
            True,
            False,
            True,
            f"{output_directory}/channels",
        ),
    ).start()

    input("Press enter to quit...")

if __name__ == "__main__":
    main()


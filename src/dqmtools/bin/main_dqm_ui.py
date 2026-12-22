import os
import threading
import click
import yappi

@click.command()
@click.argument("output_directory", default = "./")
@click.option(
    "--input_files", 
    multiple = True,
    default = [
        "/unix/dune/asztuc/data/np02vd_raw_run042511_0002_df-s02-d1_dw_0_20260205T113324.hdf5.copied",
        "/unix/dune/asztuc/data/np02vd_raw_run045097_0014_df-s02-d0_dw_0_20260818T105201.hdf5.copied",
        "/unix/dune/asztuc/data/np02vd_raw_run045097_0013_df-s02-d0_dw_0_20260818T105142.hdf5.copied",
    ],
)
def main(output_directory, input_files):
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

    counter = 0
    while(counter < 1):#len(input_files)):
        input_file = input_files[counter % len(input_files)]
        counter += 1

        from dqmtools.bin.dqm_plotter import main as dqm_plotter
        from dqmtools.bin.dqm_pds import main as dqm_pds
        from dqmtools.bin.dqm_wib_tests import main as dqm_wib_tests
        from dqmtools.bin.dqm_analyzer import main as dqm_analyzer

        yappi.start()
        threads = [
            threading.Thread(
                target = dqm_plotter.callback,
                daemon = True,
                args = (
                    input_file,
                    f"{output_directory}/EventDisplays",
                    1,
                    0,
                    1,
                    "png",
                    None,
                    None,
                ),
            ),
            threading.Thread(
                target = dqm_pds.callback,
                daemon = True,
                args = (
                    input_file,
                    f"{output_directory}/pds_plots",
                    1,
                    1,
                ),
            ),
            threading.Thread(
                target = dqm_wib_tests.callback,
                daemon = True,
                args = (
                    [input_file],
                    f"{output_directory}/WIBTests",
                    1,
                    1,
                    1,
                    False,
                    'png',
                ),
            ),
            threading.Thread(
                target = dqm_analyzer.callback,
                daemon = True,
                args = (
                    [input_file],
                    1,
                    1,
                    False,
                    True,
                    False,
                    False,
                    True,
                    f"{output_directory}/channels",
                ),
            ),
            threading.Thread(
                target = dqm_analyzer.callback,
                daemon = True,
                args = (
                    [input_file],
                    1,
                    1,
                    False,
                    True,
                    True,
                    False,
                    True,
                    f"{output_directory}/channels",
                ),
            ),
        ]

        [thread.start() for thread in threads]
        [thread.join() for thread in threads]
        yappi.convert2pstats(yappi.get_func_stats()).dump_stats(f"{counter}.pstats")

    input("Press enter to quit...")

if __name__ == "__main__":
    main()


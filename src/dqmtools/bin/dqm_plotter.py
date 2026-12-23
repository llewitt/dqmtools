#!/usr/bin/env python3


#import rawdatautils.unpack.utils
#import dqmtools.dataframe_creator as dfc
from dqmtools.dqmtools import *
from dqmtools.dqmtests import *
from dqmtools.dqmplots import *

import h5py
import hdf5libs
import os
import timeit
import pytz
import click


def make_adc_map_fig(
    element, 
    plane, 
    df_dict, 
    det_keys, 
    run,
    trigger,
    seq,
    trigger_types_str, 
    trigger_timestamp_cern, 
    output_dir,
):
    fig = plot_TPC_adc_map_mpl(
        df_dict=df_dict, 
        det_keys=det_keys,
        plane=plane, 
        ele=element,
        offset = True,
        orientation='vertical',
        colorscale='plasma',
        color_range=(-256, 256),
        run=run,
        trigger=trigger,
        seq=seq,
        figsize=(12, 8),
        title=f"Run {run}, Trigger {trigger}, {element} Plane {plane}\nTrigger Type {trigger_types_str}, {trigger_timestamp_cern} (CERN)",
    )

    fig.tight_layout()
    fig.savefig(f"{output_dir}/EventDisplay_run{run}_trigger{trigger}_seq{seq}_{element}_plane{plane}.png")

    return img_file_name

@click.command()
@click.argument('input_path', type=click.Path(exists=True))
@click.argument('output_dir', type=click.Path(exists=True))
@click.option('--component', default=None, help='Specific component to plot')
@click.option('--plane', default=None, help='Specific plane to plot')
def main(input_path, output_dir, component, plane):
    with h5py.File(input_path, 'r') as f:
        op_env = f.attrs.get("operational_environment", "")

    breakpoint()

    h5_file = hdf5libs.HDF5RawDataFile(input_path)
    records = h5_file.get_all_record_ids()

    for record in records:
        breakpoint()

        df_dict = dfc.concatenate_dataframes(dfc.process_record(
            h5_file, 
            record, 
            {}, 
            ana_data_prescale=1, 
            wvfm_data_prescale=1,
        ))

        run, trigger, seq = df_dict["trh"].index[0]
        det_keys = [
            key 
            for key in df_dict 
            if key.startswith('detw') and 'TPC' in key
        ]

        if op_env == 'np02vd' or op_env == 'np02cb':
            hd = False
        elif op_env == 'np04hd' or op_env == 'np04cb':
            hd = True
        else:
            print(f"op_env is not recognised ({op_env}).")

            return -1

        if component is not None:
            element_ids =  [int(component)]
        elif hd:
            element_ids = [1, 2, 3, 4]
        else:
            element_ids = [2, 3, 4, 5]

        element_type = "APA" if hd else "CRP"

        df_dict["trh"]['trigger_time_cern'] = pd.to_datetime(df_dict["trh"]['trigger_time'])
        df_dict['trh']['trigger_time_cern'] = df_dict['trh']['trigger_time_cern'].dt.tz_convert('Europe/Zurich')
        trigger_timestamp_cern = df_dict["trh"]["trigger_time_cern"].iloc[0]

        trigger_types_str = "("
        for trigtype in df_dict["trh"]["trigger_type_bits"].iloc[0]:
            trigger_types_str += trigtype.name[1:] + ","

        trigger_types_str = trigger_types_str[:-1] + ")"

        [
            make_adc_map_fig(
                element,
                plane,
                df_dict, 
                det_keys, 
                run,
                trigger,
                seq,
                trigger_types_str, 
                trigger_timestamp_cern, 
                output_dir,
            )
            for (
                element, 
                plane,
            ) in zip(
                [
                    f'{element_type}{i}'
                    for i in element_ids
                ],
                (
                    [int(plane)] 
                    if plane is not None 
                    else 
                    [0, 1, 2]
                )
            )
        ]

if __name__ == '__main__':
    main()


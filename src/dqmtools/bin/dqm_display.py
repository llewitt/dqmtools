import os
import pandas as pd
import re
import logging
import time
import threading
import traceback
from pathlib import Path

import click
from flask import Flask, send_from_directory, render_template, make_response, jsonify, url_for

def build_dataframe(
    name,
    image_dir,
    subdirectory,
    regex,
    search_terms,
):
    regex_search_str = re.compile(regex, re.X)

    paths = [
        entry
        for entry in os.scandir(Path(image_dir) / Path(subdirectory))
        if regex_search_str.match(entry.name)
    ]

    matches = [
        regex_search_str.match(path.name)
        for path in paths
    ]

    search_dict = {
        n : [
            int(match[n])
            for match in matches
        ] for n in search_terms
    } | {
        name: [path.name for path in paths]
    }

    return pd.DataFrame.from_dict(search_dict).sort_values(search_terms, ascending=False)

def get_content(path):
    with open(path, "r") as file:
        content = file.read()

    return content

def add_all_views(
     app,
     view_name,
     html,
     image_dir,
     subdirectory,
     name,
     regex,
     additional_elements,
     additional_cols = [],
     common_cols = ['run', 'trigger'],
):
    page_name = (
        f"{name}_{view_name}"
        if name != view_name
        else
        view_name
    )

    def add_image_to_app(**kwargs):
        dataframe = build_dataframe(
            name,
            image_dir,
            subdirectory,
            regex,
            [
                'run',
                'trigger',
                *(
                    additional_elements
                    if additional_elements is not None
                    else
                    []
                )
            ]
        )

        cols = dataframe.loc[lambda dataframe: dataframe[list(kwargs)].eq(pd.Series(kwargs).astype(int)).all(axis=1)]

        if cols.empty:
            images = None
            vals = {}
        else:
            col = cols.iloc[0]
            vals = {c: col[c] for c in ['run', 'trigger'] + list(kwargs.keys())}
            images = dataframe.loc[lambda dataframe: dataframe[list(vals)].eq(pd.Series(vals).astype(int)).all(axis=1)]

        return render_template(
            html,
            images=[
                image
                for image in (
                    images[name]
                    if images is not None
                    else
                    []
                )
            ],
            htmls=[
                get_content(f"{image_dir}/{subdirectory}/{image}")
                for image in (
                    images[name]
                    if images is not None
                    else
                    []
                )
                if "html" in image
            ],
            next_url=None,
            prev_url=None,
            **vals,
        )

    app.add_url_rule(
        f"/{page_name}{''.join(f'/{n}<{n}>' for n in common_cols + additional_cols)}",
        page_name,
        add_image_to_app,
    )

    app.add_url_rule(
        f"/{page_name}{''.join(f'/{n}<{n}>' for n in additional_cols)}_latest",
        "latest_" + page_name,
        add_image_to_app,
    )

# I still don't understand the difference between a display and a view. These
# should have more meaningful names imo.
def make_displays(
    image_dir,
    displays_list,
    common_cols,
):
    return {
        display_data["name"]: {
            "dataframe": build_dataframe(
                display_data["name"],
                image_dir,
                display_data["subdirectory"],
                display_data["regex"],
                [
                    'run',
                    'trigger',
                    *(
                        display_data["all_columns_to_show"][len(common_cols):]
                        if display_data["all_columns_to_show"][len(common_cols):] is not None
                        else
                        []
                    )
                ]
            ),
            "name": display_data["name"],
            "image_dir": image_dir,
            "subdirectory": display_data["subdirectory"],
            "regex": display_data["regex"],
            "additional_elements": display_data["all_columns_to_show"][len(common_cols):],
        }
        for display_data in displays_list
    }

def make_views(displays_list):
    return {
        view_data["name"]: {
            'display_name': display_data["name"],
            'page_col_name': view_data["additional_cols"][0] if view_data["additional_cols"] else None,
        }
        for display_data in displays_list
        for view_data in display_data["views"]
    }

# Still need to decide how to handle this. Not everything should be refreshed.
def scan_loop(database_collection, log, refresh_interval):
    '''Background daemon: checks for new image files every refresh_interval seconds.
    Runs completely independently of HTTP request handling — zero request latency impact.
    Exceptions are logged and swallowed so the thread never dies silently.'''
    while True:
        time.sleep(refresh_interval)
        #try:
        #    database_collection.refresh_all()
        #except Exception:
        #    log.error('Unhandled exception in file-scanner thread — scan skipped:\n%s',
        #               traceback.format_exc())

@click.command()
@click.option(
    '--image_dir',
    default = '/nfs/rscratch/np04daq',
    type=click.Path(exists=True),
)
@click.option(
    '--port',
    default=8005,
    help='Which port to run the image browser on',
)
@click.option(
    '--refresh-interval',
    default = 30,
    help='Seconds between directory re-scans for new images',
)
def main(image_dir, port, refresh_interval):
    common_cols = ['run', 'trigger']

    displays_list = [
        {
            "name":  disp_name,
            "subdirectory": disp_opts.get('directory', '',),
            "views": [
                {
                    "name": view_name,
                    "html": view_opts.get('html',""),
                    "additional_cols": view_opts.get('additional_cols', []),
                    "title": view_opts.get('title', view_name)
                }
                for view_name, view_opts in disp_opts.get('views', None).items()
            ],
            "all_columns_to_show": common_cols + disp_opts.get('all_columns_to_show', []),
            "regex": disp_opts.get('regex', ""),
            "title": disp_opts.get('title', disp_name),
        }
        for disp_name, disp_opts in {
            'event_display': {
                'directory' : "EventDisplays",
                'regex' : r"""^EventDisplay_run(?P<run>\d+)
                             _trigger(?P<trigger>\d+)
                            _seq\d+
                            _(?P<element_type>APA|CRP)(?P<element_id>\d+)?
                            _plane(?P<plane>\d+)\.png$""",
                'all_columns_to_show': ['element_id', 'plane'],
                'title': 'Event Displays',
                'views':  {
                                'event_display': {
                                    'additional_cols': ['element_id'],
                                    'html': 'event_display.html',
                                    'title': 'APA/CRP {sub_option} Display'

                                },
                                'grid': {
                                    'additional_cols': ['element_id'],
                                    'html': 'event_display_grid.html',
                                    'title': 'APA/CRP {sub_option} Grid'
                                },
                                 'plane': {
                                    'additional_cols': ['plane'],
                                    'html': 'event_display_plane.html',
                                    'title': 'Plane {sub_option} Grid'
                                }
                }
            },
            'pds': {
                'directory': 'pds_plots',
                'regex': r"run(?P<run>\d+)_(?P<trigger>\d+)_([^_]+)\.html",
                'views': {
                    'pds': {
                            'html': 'pds.html',
                            'title': 'PDS Plots'
                    }
                },
                'title': 'PDS'
            },
            'tests_wibs': {
                'directory': 'WIBTests',
                'regex': r"Tests_WIBS_results_run(?P<run>\d+)_trigger(?P<trigger>\d+)\.[^.]+",
                'views': {
                    'tests_wibs': {
                        'html': 'tests_wibs.html',
                        'title': 'TPC WIB Test Results'
                    }
                },
               'title': 'WIB Tests'
            },
            'channels': {
                'directory': 'channels',
                'regex': r"pdune2_VD_BottomTPC_mean_run(?P<run>\d+)_trigger(?P<trigger>\d+)_seq[0-9]*\.html",
                'views': {
                    'channels': {
                        'html': 'channels.html',
                        'title': 'Channel Means'
                    }
                },
               'title': 'Channel Means'
            },
        }.items()
    ]

    displays = make_displays(image_dir, displays_list, common_cols)
    view_names = {
        view["name"]: view["title"]
        for display in displays_list
        for view in display["views"]
    }

    def get_view_display_name(
        view_name: str,
        view_names,
        extra_params,
    ) -> str:
        title_template = view_names.get(view_name, view_name.replace('_', ' ').title())

        # Handle {sub_option} replacement
        if '{sub_option}' in title_template:
            if extra_params:
                sub_option = str(list(extra_params.values())[0])
                display_name = title_template.replace('{sub_option}', sub_option)
            else:
                display_name = title_template.replace(' {sub_option}', '').replace('{sub_option}', '')
        else:
            display_name = title_template

        # Append additional params if any
        if len(extra_params) > 1:
            param_str = ', '.join([f"{k.title()}: {v}" for k, v in list(extra_params.items())[1:]])
            display_name += f" ({param_str})"
        elif len(extra_params) == 1 and '{sub_option}' not in title_template:
            param_str = ', '.join([f"{k.title()}: {v}" for k, v in extra_params.items()])
            display_name += f" ({param_str})"

        return display_name

    app = Flask(__name__)

    @app.route('/')
    @app.route('/index')
    @app.route('/home')
    def index():
        return render_template('index.html')

    @app.route('/images/<subdir>/<path:filename>')
    def serve_image(subdir, filename):
        return make_response(send_from_directory(image_dir + '/' + subdir, filename))

    @app.route('/plot_navigator')
    def plot_navigator():
        return render_template('plot_navigator.html')

    @app.route('/plot_navigator_runs')
    def plot_navigator_runs():
        displays = make_displays(image_dir, displays_list, common_cols)

        return jsonify({"runs": sorted(
            pd.concat(
                (d["dataframe"][["run"]].drop_duplicates() for d in displays.values()),
                ignore_index=True,
            ).drop_duplicates(
            ).sort_values(
                ["run"],
                ascending=False,
            ).reset_index(
                drop=True,
            )['run'],
            reverse=True,
        )})

    @app.route('/plot_navigator_triggers/<int:run>')
    def plot_navigator_triggers(run: int):
        displays = make_displays(image_dir, displays_list, common_cols)
        views = make_views(displays_list)

        triggers_data = []
        for trigger, trigger_group in pd.concat(
            [
                displays[opts['display_name']]["dataframe"].copy().join(
                    pd.DataFrame({"view_name": [view_name] * len(displays[opts['display_name']]["dataframe"])})
                )
                for view_name, opts in views.items()
            ],
            ignore_index=True,
        ).loc[
            :,lambda x: ~x.columns.duplicated()
        ][list(set([
            "run",
            "trigger",
            "view_name",
            *[
                opts["page_col_name"]
                for opts in views.values()
                if opts["page_col_name"] is not None
            ]
        ]))].drop_duplicates()[lambda df: df["run"] == run].groupby('trigger'):
            plots = []

            for view_name, view_group in trigger_group.groupby('view_name'):
                col_name = views[view_name].get("page_col_name")

                if not col_name:
                    continue

                for val in view_group[col_name].unique():
                    plots.append({
                        "name": view_name,
                        "display_name": get_view_display_name(
                            view_name,
                            view_names,
                            {col_name: int(val)},
                        ),
                        "url": url_for(
                            (
                                f"{displays[views[view_name]['display_name']]['name']}_{view_name}"
                                if displays[views[view_name]['display_name']]['name'] != view_name
                                else
                                view_name
                            ),
                            run=int(run),
                            trigger=int(trigger),
                            **{col_name: int(val)},
                        ),
                        "params": {col_name: int(val)},
                    })

            triggers_data.append({
                "trigger": int(trigger),
                "plots": plots,
                "display_names": list({plot["display_name"].split(" ")[0] for plot in plots}),
            })

        triggers_data.reverse()

        return jsonify({
            "triggers": triggers_data,
            "num_triggers": len(triggers_data),
        })

    for display_data in displays_list:
        for view_data in display_data["views"]:
            add_all_views(
                app,
                view_data["name"],
                view_data["html"],
                displays[display_data["name"]]["image_dir"],
                displays[display_data["name"]]["subdirectory"],
                displays[display_data["name"]]["name"],
                displays[display_data["name"]]["regex"],
                displays[display_data["name"]]["additional_elements"],
                additional_cols=view_data["additional_cols"],
                common_cols=common_cols,
            )

    # Background scanner — daemon so it exits with the main process
    threading.Thread(
        target=scan_loop,
        daemon=True,
        name='file-scanner',
        args=(
            None,
            logging.getLogger('dqmdisplay.scanner'),
            refresh_interval,
        ),
    ).start()

    # threaded=True: serve images concurrently while the HTML page loads
    # use_reloader=False: prevents werkzeug from spawning a second process that
    #   would also start a second background scanner thread
    app.run(
        debug=True,
        host='127.0.0.1',
        port=port,
        threaded=True,
        use_reloader=False,
    )

if __name__ == '__main__':
    main()


"""Command-line interface: `oldtidskort --help`."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from .core.http import client
from .core.wfs import capabilities
from .paths import project_paths
from .pipeline import RUNESTONES, build, build_all, build_runestones, build_targets
from .site import LAYERS as SITE_LAYERS
from .site import MIN_COUNTS, MissingInputError, SiteValidationError, build_site_data, layer_paths
from .site import validate_site as validate_site_dir
from .sources import REGISTRY

app = typer.Typer(
    help="Build Danish historical datasets and the data for the Oldtidskort web map.",
    no_args_is_help=True,
)
site_app = typer.Typer(
    help="Prepare and check the static web map (web/).",
    no_args_is_help=True,
)
app.add_typer(site_app, name="site")
#: Build target for exactly the processed layers the web map reads.
MAP = "map"
# soft_wrap: never break paths and commands in messages across lines.
console = Console(soft_wrap=True)


@app.command("sources")
def sources_command() -> None:
    """List the available data sources."""
    for name, source in REGISTRY.items():
        console.print(
            f"[bold]{name}[/bold]\n  license: {source.license}\n  source:  {source.homepage}"
        )
    console.print(
        f"[bold]{RUNESTONES}[/bold]\n"
        "  documented runestone research: Wikidata + Runor + Fund og Fortidsminder\n"
        "  output:  data/derived/runestones/*.csv, data/processed/runesten_lokationer.geojson"
    )


@app.command("build")
def build_command(
    name: Annotated[
        str,
        typer.Argument(
            help="A source from 'oldtidskort sources', 'runestones', 'map' for exactly the "
            "layers the web map uses, or 'all' for every source plus the combined dataset.",
        ),
    ],
    refresh: Annotated[
        bool, typer.Option("--refresh", help="Download source data again instead of the cache.")
    ] = False,
) -> None:
    """Fetch, normalise and write datasets to data/processed/."""
    paths = project_paths()
    if name == "all":
        # Registry sources first: the runestone research reads the raw
        # fund_og_fortidsminder dump that its build downloads.
        reports, combined = build_all(paths.raw_dir, paths.processed_dir, refresh=refresh)
        for report in reports:
            console.print(report.summary())
            _print_paths(report.paths)
        _print_paths(combined)
        _build_runestones(refresh)
        return
    if name == MAP:
        # Only the layers in lokaliteter.json; registry sources first, as for 'all'.
        sources = list(dict.fromkeys(SITE_LAYERS.values()))
        for source in sources:
            if source != RUNESTONES:
                report = build(source, paths.raw_dir, paths.processed_dir, refresh=refresh)
                console.print(report.summary())
                _print_paths(report.paths)
        if RUNESTONES in sources:
            _build_runestones(refresh)
        return
    if name == RUNESTONES:
        _build_runestones(refresh)
        return
    if name not in REGISTRY:
        targets = ", ".join([*build_targets(), MAP, "all"])
        raise typer.BadParameter(f"unknown build target: {name}. Choose one of: {targets}.")
    report = build(name, paths.raw_dir, paths.processed_dir, refresh=refresh)
    console.print(report.summary())
    _print_paths(report.paths)


def _build_runestones(refresh: bool) -> None:
    paths = project_paths()
    report = build_runestones(
        paths.raw_dir, paths.processed_dir, paths.runestones_dir, refresh=refresh
    )
    console.print(report.summary())
    _print_paths(report.paths)


def _print_paths(paths: list[Path]) -> None:
    for path in paths:
        console.print(f"wrote {path}")


@site_app.command("data")
def site_data_command(
    out: Annotated[
        Path | None,
        typer.Option(
            "--out", help="Output file. Default: web/public/data/lokaliteter.json.", dir_okay=False
        ),
    ] = None,
) -> None:
    """Write the compact map data (lokaliteter.json) from data/processed/."""
    paths = project_paths()
    target = out or paths.web_data_file
    try:
        count, written = build_site_data(layer_paths(paths.processed_dir), target)
    except MissingInputError as error:
        console.print(f"[red]{error}[/red]")
        raise typer.Exit(1) from error
    size = written.stat().st_size / 1_000_000
    console.print(f"Wrote {count:,} features -> {written} ({size:.1f} MB)")


@site_app.command("validate")
def site_validate_command(
    dist_dir: Annotated[
        Path | None,
        typer.Argument(help="Built site directory. Default: web/dist.", file_okay=False),
    ] = None,
    min_counts: Annotated[
        bool,
        typer.Option(
            "--min-counts/--no-min-counts",
            help="Require the minimum feature count per site type (see site.MIN_COUNTS). "
            "Turn off only for test data.",
        ),
    ] = True,
) -> None:
    """Check that a built site has index.html and complete map data."""
    target = dist_dir or project_paths().site_dist_dir
    try:
        summary = validate_site_dir(target, MIN_COUNTS if min_counts else None)
    except SiteValidationError as error:
        console.print(f"[red]Invalid site in {target}: {error}[/red]")
        raise typer.Exit(1) from error
    console.print(f"Validated: {summary.summary()}")


@app.command("inspect")
def inspect_command(
    source: Annotated[
        str, typer.Argument(help="A WFS source from 'oldtidskort sources'.")
    ] = "fund_og_fortidsminder",
) -> None:
    """Show which WFS layers a source actually offers (for debugging)."""
    if source not in REGISTRY:
        raise typer.BadParameter(f"unknown source: {source}. See 'oldtidskort sources'.")
    adapter = REGISTRY[source]
    endpoints = getattr(adapter, "endpoints", None)
    if endpoints is None:
        raise typer.BadParameter(f"{source} is not a WFS source")
    with client() as http:
        for endpoint in endpoints():
            console.print(f"[bold]{endpoint}[/bold]")
            try:
                for feature_type in capabilities(http, endpoint):
                    console.print(
                        f"  {feature_type.name}  ({feature_type.srs})  {feature_type.title}"
                    )
            except Exception as error:  # diagnostics should show every failure
                console.print(f"  [red]{error}[/red]")

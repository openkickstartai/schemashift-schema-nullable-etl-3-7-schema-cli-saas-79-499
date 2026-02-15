"""SchemaShift CLI — Schema drift detection for data pipelines."""
import sys
import click
from rich.console import Console
from rich.table import Table
from schemashift import SchemaShift

console = Console()


@click.group()
def cli():
    """SchemaShift — Detect schema drift before it breaks your pipelines."""


@cli.command()
@click.argument("url")
@click.option("--name", "-n", default=None, help="Datasource identifier")
def snapshot(url, name):
    """Capture a schema snapshot from a database."""
    ss = SchemaShift()
    schema = ss.capture(url, name)
    total_cols = sum(len(cols) for cols in schema.values())
    console.print(f"[green]✓[/green] Captured {len(schema)} tables, {total_cols} columns")


@cli.command()
@click.argument("datasource")
@click.option("--fail-on-breaking/--no-fail", default=True, help="Exit 1 on breaking changes")
def diff(datasource, fail_on_breaking):
    """Detect schema drift between the latest two snapshots."""
    ss = SchemaShift()
    new_schema = ss.get_latest(datasource, offset=0)
    old_schema = ss.get_latest(datasource, offset=1)
    if not old_schema or not new_schema:
        console.print("[yellow]Need ≥ 2 snapshots to diff. Run 'snapshot' twice.[/yellow]")
        return
    changes = ss.diff(old_schema, new_schema)
    if not changes:
        console.print("[green]✓ No schema drift detected[/green]")
        return
    t = Table(title="Schema Drift Report")
    for col_name in ["Severity", "Table", "Column", "Change", "Detail"]:
        t.add_column(col_name)
    breaking_count = 0
    for c in changes:
        color = {"BREAKING": "red", "WARNING": "yellow", "INFO": "green"}[c.severity]
        detail = f"{c.old_value} → {c.new_value}" if c.old_value else ""
        t.add_row(f"[{color}]{c.severity}[/{color}]", c.table, c.column, c.change_type, detail)
        breaking_count += c.severity == "BREAKING"
    console.print(t)
    if breaking_count and fail_on_breaking:
        console.print(f"[red]✗ {breaking_count} breaking change(s) — pipeline blocked[/red]")
        sys.exit(1)


@cli.command()
@click.argument("src", metavar="SRC_TABLE.COLUMN")
@click.argument("dst", metavar="DST_TABLE.COLUMN")
def lineage(src, dst):
    """Register column-level lineage between two table.column references."""
    ss = SchemaShift()
    st, sc = src.rsplit(".", 1)
    dt, dc = dst.rsplit(".", 1)
    ss.add_lineage(st, sc, dt, dc)
    console.print(f"[green]✓[/green] Registered lineage: {src} → {dst}")


@cli.command()
@click.argument("target", metavar="TABLE.COLUMN")
def impact(target):
    """Show all downstream dependencies affected by a column change."""
    ss = SchemaShift()
    t, c = target.rsplit(".", 1)
    affected = ss.impact(t, c)
    if not affected:
        console.print("[green]No downstream dependencies found[/green]")
        return
    console.print(f"[red]⚠ {len(affected)} downstream dependencies affected:[/red]")
    for a in affected:
        console.print(f"  → {a['table']}.{a['column']}")


if __name__ == "__main__":
    cli()

"""
Take Qdrant collection snapshots and download them locally.

Usage:
    uv run backup_collection.py                         # snapshots all 3 default collections
    uv run backup_collection.py --collection paper_database
    uv run backup_collection.py --collection paper_database --collection paper_citations
    uv run backup_collection.py --output-dir snapshots/
"""

import sys
import click
import requests
from pathlib import Path
from datetime import datetime

DEFAULT_COLLECTIONS = (
    "paper_database",
    "paper_citations",
    "videotranscribe_2026_05_05",
)


def snapshot_collection(base_url: str, collection: str, output_path: Path) -> bool:
    click.echo(f"\nCreating snapshot for '{collection}' ...")
    res = requests.post(f"{base_url}/collections/{collection}/snapshots")
    if res.status_code != 200:
        click.echo(f"ERROR: Failed to create snapshot — {res.status_code} {res.text}", err=True)
        return False

    snapshot_name = res.json()["result"]["name"]
    click.echo(f"Snapshot created: {snapshot_name}")

    click.echo("Downloading ...")
    download_url = f"{base_url}/collections/{collection}/snapshots/{snapshot_name}"
    with requests.get(download_url, stream=True) as r:
        if r.status_code != 200:
            click.echo(f"ERROR: Download failed — {r.status_code}", err=True)
            return False

        out_file = output_path / snapshot_name
        with open(out_file, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

    size_mb = out_file.stat().st_size / (1024 * 1024)
    click.echo(f"Saved: {out_file} ({size_mb:.1f} MB)")
    return True


@click.command()
@click.option("--collection", "collections", multiple=True,
              help="Collection to snapshot. Repeat for multiple. Defaults to all 3 collections.")
@click.option("--host", default="localhost", show_default=True, help="Qdrant host.")
@click.option("--port", default=6333, show_default=True, help="Qdrant port.")
@click.option("--output-dir", default="snapshots", show_default=True,
              help="Directory to save snapshot files.")
def main(collections: tuple, host: str, port: int, output_dir: str):
    """Create and download Qdrant collection snapshots."""
    base_url = f"http://{host}:{port}"
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    targets = collections if collections else DEFAULT_COLLECTIONS
    click.echo(f"Snapshotting {len(targets)} collection(s): {', '.join(targets)}")
    click.echo(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    failed = []
    for collection in targets:
        ok = snapshot_collection(base_url, collection, output_path)
        if not ok:
            failed.append(collection)

    click.echo("\n--- Done ---")
    if failed:
        click.echo(f"FAILED: {', '.join(failed)}", err=True)
        sys.exit(1)
    else:
        click.echo(f"All {len(targets)} snapshot(s) saved to: {output_path}/")


if __name__ == "__main__":
    main()

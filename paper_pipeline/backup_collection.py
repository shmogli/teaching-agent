"""
Take a Qdrant collection snapshot and download it locally.

Usage:
    uv run backup_collection.py --collection paper_database
    uv run backup_collection.py --collection paper_citations
    uv run backup_collection.py --collection paper_database --output-dir snapshots/
"""

import sys
import click
import requests
from pathlib import Path
from datetime import datetime


@click.command()
@click.option("--collection", required=True,
              help="Qdrant collection to snapshot (e.g. paper_database, paper_citations).")
@click.option("--host", default="localhost", show_default=True, help="Qdrant host.")
@click.option("--port", default=6333, show_default=True, help="Qdrant port.")
@click.option("--output-dir", default="snapshots", show_default=True,
              help="Directory to save the snapshot file.")
def main(collection: str, host: str, port: int, output_dir: str):
    """Create and download a Qdrant collection snapshot."""
    base_url = f"http://{host}:{port}"
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    click.echo(f"Creating snapshot for '{collection}' ...")
    res = requests.post(f"{base_url}/collections/{collection}/snapshots")
    if res.status_code != 200:
        click.echo(f"ERROR: Failed to create snapshot — {res.status_code} {res.text}", err=True)
        sys.exit(1)

    snapshot_name = res.json()["result"]["name"]
    click.echo(f"Snapshot created: {snapshot_name}")

    click.echo("Downloading ...")
    download_url = f"{base_url}/collections/{collection}/snapshots/{snapshot_name}"
    with requests.get(download_url, stream=True) as r:
        if r.status_code != 200:
            click.echo(f"ERROR: Download failed — {r.status_code}", err=True)
            sys.exit(1)

        out_file = output_path / snapshot_name
        with open(out_file, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

    size_mb = out_file.stat().st_size / (1024 * 1024)
    click.echo(f"Saved: {out_file} ({size_mb:.1f} MB)")
    click.echo(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()

#!/bin/bash
# Restore Qdrant collections from local snapshot files to a remote Qdrant instance.
# Usage: ./restore_snapshots.sh
# Target: http://10.0.10.58:6333

set -e

QDRANT_URL="http://10.0.10.58:6333"
SNAPSHOTS_DIR="$(dirname "$0")/snapshots"

if [ ! -d "$SNAPSHOTS_DIR" ]; then
    echo "ERROR: snapshots/ directory not found. Run ./snapshot_all.sh first."
    exit 1
fi

echo "========================================"
echo " Restoring snapshots to $QDRANT_URL"
echo "========================================"

restore_collection() {
    local collection=$1
    local snapshot_file
    snapshot_file=$(ls "$SNAPSHOTS_DIR"/${collection}-*.snapshot 2>/dev/null | sort | tail -1)

    if [ -z "$snapshot_file" ]; then
        echo "  [SKIP] No snapshot found for '$collection'"
        return
    fi

    echo ""
    echo "  Restoring '$collection' from $(basename "$snapshot_file") ..."

    http_code=$(curl -s -o /dev/null -w "%{http_code}" -X POST \
        "$QDRANT_URL/collections/$collection/snapshots/upload?priority=snapshot" \
        -H "Content-Type: multipart/form-data" \
        -F "snapshot=@$snapshot_file")

    if [ "$http_code" = "200" ] || [ "$http_code" = "202" ]; then
        echo "  [✓] '$collection' restore accepted (HTTP $http_code)"
    else
        echo "  [✗] '$collection' restore failed (HTTP $http_code)"
    fi
}

restore_collection "videotranscribe_2026_05_05"
restore_collection "paper_database"
restore_collection "paper_citations"

echo ""
echo "========================================"
echo " Done. Verify at $QDRANT_URL/dashboard"
echo "========================================"

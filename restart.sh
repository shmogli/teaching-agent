#!/bin/bash
# Restart the full teaching-agent stack.
# Usage: ./restart.sh

cd "$(dirname "$0")"

./stop.sh
echo ""
sleep 2
./start.sh

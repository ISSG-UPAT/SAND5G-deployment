#!/bin/sh
set -eu

CONFIG_FILE=${CONFIG_FILE:-conf.yaml}
OUTPUT_FILE=${OUTPUT_FILE:-metrics_output.json}

exec python /home/promy/app/main.py --docker --config "$CONFIG_FILE" --output "$OUTPUT_FILE"

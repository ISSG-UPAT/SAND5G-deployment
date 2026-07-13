#!/bin/bash

mkdir -p logs

/usr/bin/rkhunter \
  --check \
  --skip-keypress \
  --nocolors \
  --logfile logs/rkhunter.log \
  --report-warnings-only \
  > logs/rkhunter-warnings.log 2>&1

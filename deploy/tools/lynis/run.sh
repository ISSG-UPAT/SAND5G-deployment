#!/bin/bash

mkdir -p logs

lynis audit system \
  --cronjob \
  --quick \
  --auditor "SAND5GAutomations" \
  --logfile logs/lynis.log \
  --report-file logs/lynis-report.dat

# SAND5G Snort Tool

Snort 3 IDS/IPS container for the SAND5G Docker full-stack testbed.

## Quick start

```bash
# One-time: build the base image from source (slow — only needed once)
make build

# Fast iteration: rebuild scripts layer only
make build-modified

# Run standalone with defaults (IDS_MODE=n2, NFQ 0)
make up
make logs
make down
```

## Rules-file selection

`run_snort.sh` picks the rules file by this precedence:

1. **`IDS_RULES_FILE` env var** — explicit override, wins unconditionally.
2. **`/home/snorty/custom/${IDS_MODE}.rules`** — auto-selected when `IDS_MODE` is any of
   `n2 | n3 | n4 | sbi | n6 | off`. This is the normal path for all experiment modes.
3. **Legacy `RULES_FILE`** — Dockerfile default (`local.rules`), only reachable when
   `IDS_MODE` is unset or `custom`.

Per-interface rule files already exist in `volumes/custom/`:

| File | Loaded for | Content |
|---|---|---|
| `n2.rules` | `IDS_MODE=n2` | SCTP NGAP flood / association anomalies (N2/port 38412) |
| `n3.rules` | `IDS_MODE=n3` | GTP-U flood / malformed encapsulation (N3/UDP 2152) |
| `n4.rules` | `IDS_MODE=n4` | PFCP heartbeat / session flood (N4/UDP 8805) |
| `sbi.rules` | `IDS_MODE=sbi` | HTTP/2 SBI endpoint probing (TCP 7777) |
| `off.rules` | `IDS_MODE=off` | Empty — idle container, no signatures |
| `local.rules` | Demo / legacy only | Empty on production; demo set at `volumes/custom/rules/local.rules` |

> **Important for Docker compose**: do NOT set `IDS_RULES_FILE` in
> `docker-compose.ids.yml`. That override silences the auto-selection above and pins every
> mode to the same file. The k8s daemonset does not set it, and neither should the compose
> file. See the troubleshooting doc for what goes wrong when it is set:
> `docs/dev/troubleshooting/snort-docker-wrong-rules-file.md`.

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `IDS_MODE` | `off` | Interface mode: `n2`, `n3`, `n4`, `sbi`, `n6`, `off`, `custom` |
| `IDS_QUEUE` | `0` | NFQueue number (Suricata uses 1) |
| `IDS_RULES_FILE` | *(not set)* | Explicit rules override — leave unset to use auto-selection |
| `IDS_CONF_FILE` | `/home/snorty/custom/custom_snort.lua` | Snort Lua config |
| `IDS_VERBOSE` | `0` | Set to `1` for verbose output |
| `IDS_DAQ_MODE` | `nfq` | DAQ: `nfq`, `afpacket`, or passive |
| `N3_IF` | `ens3` | GTP-U outer interface (n3 mode) |
| `TUN_IF` | `ogstun` | UPF tunnel interface (n3/n6 mode) |

## Scripts

All scripts live in `volumes/scripts/` and are baked into the image via `Dockerfile-modified`.
The entrypoint chain is: `entrypoint.sh` → `run_snort_notify.sh` → `run_snort.sh`.

- **`entrypoint.sh`** — sets up iptables NFQUEUE rules for the active mode, then execs the
  notify wrapper. Cleans up iptables on SIGTERM.
- **`run_snort_notify.sh`** — watches the rules file with `inotifywait` and restarts Snort
  when rules change (hot-reload). Falls back to exec if inotifywait is unavailable.
- **`run_snort.sh`** — resolves the rules file, builds the `snort` command line, runs Snort.

To update scripts without a full rebuild:
```bash
# Edit files in volumes/scripts/, then:
make build-modified
```

## Volumes

| Host path | Container path | Purpose |
|---|---|---|
| `volumes/custom/` | `/home/snorty/custom/` | Rules files + Lua config (live-editable) |
| `volumes/alerts/` | `/home/snorty/alerts/` | Alert output (`alert_json.txt`) |

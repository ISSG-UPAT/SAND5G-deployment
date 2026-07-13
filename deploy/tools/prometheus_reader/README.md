# Prometheus Reader

Prometheus Reader is a small Python collector that periodically queries Prometheus instant-query endpoints and writes the returned metric samples to a rolling JSON file.

The full operations guide is in:

```text
docs/deploy/tools/prometheus_reader/README.md
```

## Quick Start

From this directory:

```bash
docker compose up -d --build
docker compose logs -f prometheus-reader
```

The default Compose deployment reads:

```text
volumes/custom/conf.yaml
```

and writes:

```text
volumes/alerts/metrics_output.json
```

Stop it with:

```bash
docker compose down
```

## Local Checks

```bash
make lint
```

The lint target compile-checks the Python collector source. It does not contact
Prometheus or start the long-running collection loop.

## Configuration

Edit `volumes/custom/conf.yaml`.

Minimal example:

```yaml
prometheus:
  - name: open5GS_k8s
    url: http://10.1.6.254:30090
    enabled: true
    queries:
      - name: amf_related_metrics
        metrics:
          - name: gnb
            query: "gnb"
          - name: ran_ue
            query: "ran_ue"

scrape_interval: 10
number_of_records_to_keep_in_json: 10
```

Important behavior:

- `url` must point to a Prometheus server, not a raw exporter `/metrics` endpoint.
- The reader calls `GET <url>/api/v1/query`.
- `enabled` is currently informational; entries with `enabled: false` are still processed.
- `number_of_records_to_keep_in_json` limits retained collection cycles, not individual metric samples.

## Output

The output file contains a top-level `history` array. Each entry is one collection cycle with a `collected_at` timestamp and a `metrics` list.

Each metric sample includes:

- `prometheus`
- `query_family`
- `metric_name`
- `query`
- `value`
- `timestamp`
- `labels`
- `error`

The writer rewrites one pretty-printed JSON document. It does not append newline-delimited JSON events, so Filebeat-style structured ingestion needs a conversion step or a writer change.

## Local Python Run

```bash
cd src/app
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python main.py --config ../../volumes/custom/conf.yaml --output ../../volumes/alerts/metrics_output.json
```

The process runs continuously until stopped.

## Logging

The active collector uses Python logging and writes progress, connectivity
checks, query summaries, and collection counts to standard output. Docker
captures those logs, so `docker compose logs -f prometheus-reader` is the
primary way to observe collection behavior.

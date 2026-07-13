import yaml
import logging
import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
from configManager import ConfigManager
from promCheck import (
    check_prometheus_connections,
    check_prometheus_queries,
    collect_prometheus_metrics,
)
import time
import argparse

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

APP_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_DIR = APP_ROOT / "volumes" / "custom"
DEFAULT_OUTPUT_DIR = APP_ROOT / "volumes" / "alerts"


def resolve_runtime_path(
    raw_path: str,
    *,
    env_file_var: str,
    env_dir_var: str,
    default_dir: Path,
) -> Path:
    candidate = Path(raw_path).expanduser()
    if candidate.is_absolute() or candidate.parent != Path("."):
        return candidate

    env_file = os.getenv(env_file_var)
    if env_file:
        return Path(env_file).expanduser()

    if candidate.exists():
        return candidate.resolve()

    runtime_dir = Path(os.getenv(env_dir_var, str(default_dir))).expanduser()
    return runtime_dir / candidate


class Reader:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.args = self.prepare_arguments()
        self.config_path = resolve_runtime_path(
            self.args.config,
            env_file_var="PROMETHEUS_READER_CONFIG_FILE",
            env_dir_var="PROMETHEUS_READER_CONFIG_DIR",
            default_dir=DEFAULT_CONFIG_DIR,
        )
        self.output_path = None
        print(f"Resolved configuration path: {self.config_path}")

    def prepare_arguments(self):
        parser = argparse.ArgumentParser(description="Prometheus Metrics Collector")
        parser.add_argument(
            "--config", default="conf.yaml", help="Path to the config file"
        )
        parser.add_argument(
            "--output",
            help="Path to the output JSON file",
        )
        return parser.parse_args()

    def setup_output_path(self, output_name: str):
        self.output_path = resolve_runtime_path(
            output_name,
            env_file_var="PROMETHEUS_READER_OUTPUT_FILE",
            env_dir_var="PROMETHEUS_READER_OUTPUT_DIR",
            default_dir=DEFAULT_OUTPUT_DIR,
        )
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        print(f"Output JSON file path set to: {self.output_path}")

    def format_human_timestamp(self, ts: Any) -> str:
        if ts is None:
            return "n/a"
        try:
            return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S UTC"
            )
        except (TypeError, ValueError, OSError):
            return "invalid_timestamp"

    def print_gathered_metrics(self, metrics: List[Dict[str, Any]]) -> None:
        if not metrics:
            print("No metrics were gathered in this cycle.")
            return

        print("Gathered metrics:")
        for sample in metrics:
            if sample.get("error"):
                continue

            raw_ts = sample.get("timestamp")
            human_ts = self.format_human_timestamp(raw_ts)

            print(
                f"- {sample.get('prometheus')} | {sample.get('query_family')} | {sample.get('metric_name')} = "
                f"{sample.get('value')} @ {human_ts} (raw={raw_ts}) labels={sample.get('labels')}"
            )

    def save_metrics_to_json(
        self, metrics: List[Dict[str, Any]], file_path: str, max_records: int
    ) -> None:

        payload = {
            "collected_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "count": len(metrics),
            "metrics": metrics,
        }

        existing = {"history": []}
        if self.output_path.exists():
            try:
                with self.output_path.open("r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict) and isinstance(
                        loaded.get("history"), list
                    ):
                        existing = loaded
            except (json.JSONDecodeError, OSError):
                # Reset malformed or unreadable output file.
                existing = {"history": []}

        existing["history"].append(payload)

        if max_records > 0 and len(existing["history"]) > max_records:
            existing["history"] = existing["history"][-max_records:]

        with self.output_path.open("w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2)

        print(
            f"Saved {len(metrics)} metrics to {self.output_path}. "
            f"Stored {len(existing['history'])} record(s) (max={max_records})."
        )

    def start_collection_job(self, config_manager):
        interval = config_manager.config.get("scrape_interval", 30)
        output_name = self.args.output or config_manager.config.get(
            "output_file", "metrics_output.json"
        )
        if self.output_path is None:
            self.setup_output_path(output_name)
        max_records = config_manager.config.get(
            "number_of_records_to_keep_in_json", 100
        )
        if not isinstance(max_records, int) or max_records < 1:
            max_records = 100
        print(f"Starting recurring collection job. Interval: {interval}s")
        print(f"Metrics JSON output file: {self.output_path}")
        print(f"JSON max records to keep: {max_records}")
        cnt = 0
        while True:
            cnt += 1
            print("*" * 63)
            print(f"Collection cycle {cnt} started.")
            prom_configs = config_manager.config.get("prometheus", [])
            prom_results = check_prometheus_connections(
                config_manager.config.get("prometheus", [])
            )
            query_results = check_prometheus_queries(
                config_manager.config.get("prometheus", [])
            )
            print(query_results)
            live_names = {p.get("name") for p in prom_results if p.get("is_live")}
            live_prom = [p for p in prom_configs if p.get("name") in live_names]

            if not live_prom:
                print("No live Prometheus instances in this cycle.")
            else:
                print(
                    f"{len(live_prom)} live Prometheus instances found. Proceeding to collect metrics."
                )
                metrics = collect_prometheus_metrics(live_prom)
                ok = [m for m in metrics if not m.get("error")]
                failed = [m for m in metrics if m.get("error")]
                print(
                    f"Collected {len(ok)} metric samples, {len(failed)} errors in this cycle."
                )
                self.print_gathered_metrics(ok)
                self.save_metrics_to_json(ok, str(self.output_path), max_records)
            # ok = [m for m in metrics if not m.get("error")]
            # failed = [m for m in metrics if m.get("error")]
            # print(f"Collected {len(ok)} metric samples, {len(failed)} errors in this cycle.")

            # for sample in ok[:5]:
            #     print(
            #         f"[{sample['prometheus']}] {sample['metric_name']}={sample['value']} "
            #         f"labels={sample['labels']}"
            #     )

            time.sleep(interval)

    def main(self):

        print("Lets start working on this PoC")

        config_manager = ConfigManager(self.config_path)
        output_name = self.args.output or config_manager.config.get(
            "output_file", "metrics_output.json"
        )
        self.setup_output_path(output_name)
        # prometheus_config = config_manager.get_prometheus("open5GS_k8s")
        # if prometheus_config:
        #     print(f"Prometheus URL: {prometheus_config['url']}")
        # else:
        #     print("Prometheus config not found")
        # For demonstration, print the entire config
        print("Loaded Configuration:")
        print(config_manager.config)
        print("****************************************************************")
        print("****************************************************************")
        print("****************************************************************")
        # Check if prometheus are live
        prom_results = check_prometheus_connections(
            config_manager.config.get("prometheus", [])
        )
        for r in prom_results:
            print(r)
            if r["is_live"]:
                print(f"Prometheus {r['name']} is live!")
            else:
                print(
                    f"Prometheus {r['name']} is not reachable. status={r['status_code']} error={r['error']}"
                )

        # Check if prometheus has queries defined
        query_results = check_prometheus_queries(
            config_manager.config.get("prometheus", [])
        )
        for r in query_results:
            if r["has_queries"]:
                print(
                    f"Prometheus {r['name']} has {r['n_queries']} queries defined with total of {r['n_metrics']} metrics."
                )
            else:
                print(
                    f"Prometheus {r['name']} has no queries defined. error={r['error']}"
                )

        print("Finished checking Prometheus instances.")
        print("****************************************************************")
        print("****************************************************************")
        print("****************************************************************")
        # prom_results = check_prometheus_connections(config_manager.config.get("prometheus", []))
        for r in prom_results:
            # print(r)
            if r["is_live"]:
                print(f"Prometheus {r['name']} is live!")
                for q in query_results:
                    if q["name"] == r["name"]:
                        if q["has_queries"]:
                            print(
                                f"Prometheus {r['name']} has {q['n_queries']} queries defined with total of {q['n_metrics']} metrics."
                            )
                            # this means that the prometheus is live and has queries defined, we can proceed to execute the queries and collect metrics
                            # call a funciton to start gathering metrics

                # print(query_results)
            else:
                print(
                    f"Prometheus {r['name']} is not reachable. status={r['status_code']} error={r['error']}"
                )

        self.start_collection_job(config_manager)


if __name__ == "__main__":
    reader = Reader(None)
    reader.main()

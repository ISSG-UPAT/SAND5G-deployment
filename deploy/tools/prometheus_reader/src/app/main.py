import argparse
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from configManager import ConfigManager
from promCheck import (
    check_prometheus_connections,
    check_prometheus_queries,
    collect_prometheus_metrics,
)


logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class Reader:
    """Long-running Prometheus collector process."""

    def __init__(self, config_manager):
        self.root_dir = Path("/home/promy")
        self.config_manager = config_manager
        self.args = self.prepare_arguments()
        self.setup_output_path()
        logger.info("Running in Docker environment: %s", self.args.docker)

    def prepare_arguments(self):
        parser = argparse.ArgumentParser(description="Prometheus Metrics Collector")
        parser.add_argument(
            "--config", default="conf.yaml", help="Path to the config file"
        )
        parser.add_argument(
            "--docker", action="store_true", help="Indicates if running inside Docker"
        )
        parser.add_argument(
            "--output",
            default="metrics_output.json",
            help="Path to the output JSON file",
        )
        return parser.parse_args()

    def setup_output_path(self):
        if self.args.docker:
            logger.info(
                "Running inside Docker, so only looking for output in %s/alerts/",
                self.root_dir,
            )
            self.output_path = Path(self.root_dir, "alerts", self.args.output)
        else:
            self.output_path = Path(self.args.output)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        logger.info("Output JSON file path set to: %s", self.output_path)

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
            logger.info("No metrics were gathered in this cycle.")
            return

        logger.info("Gathered metrics:")
        for sample in metrics:
            if sample.get("error"):
                continue

            raw_ts = sample.get("timestamp")
            human_ts = self.format_human_timestamp(raw_ts)
            logger.info(
                "- %s | %s | %s = %s @ %s (raw=%s) labels=%s",
                sample.get("prometheus"),
                sample.get("query_family"),
                sample.get("metric_name"),
                sample.get("value"),
                human_ts,
                raw_ts,
                sample.get("labels"),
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
                existing = {"history": []}

        existing["history"].append(payload)

        if max_records > 0 and len(existing["history"]) > max_records:
            existing["history"] = existing["history"][-max_records:]

        with self.output_path.open("w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2)

        logger.info(
            "Saved %s metrics to %s. Stored %s record(s) (max=%s).",
            len(metrics),
            self.output_path,
            len(existing["history"]),
            max_records,
        )

    def start_collection_job(self, config_manager):
        interval = config_manager.config.get("scrape_interval", 30)
        max_records = config_manager.config.get(
            "number_of_records_to_keep_in_json", 100
        )
        if not isinstance(max_records, int) or max_records < 1:
            max_records = 100

        logger.info("Starting recurring collection job. Interval: %ss", interval)
        logger.info("Metrics JSON output file: %s", self.output_path)
        logger.info("JSON max records to keep: %s", max_records)

        cnt = 0
        while True:
            cnt += 1
            logger.info("%s", "*" * 63)
            logger.info("Collection cycle %s started.", cnt)
            prom_configs = config_manager.config.get("prometheus", [])
            prom_results = check_prometheus_connections(prom_configs)
            query_results = check_prometheus_queries(prom_configs)
            logger.info("Query configuration summary: %s", query_results)

            live_names = {p.get("name") for p in prom_results if p.get("is_live")}
            live_prom = [p for p in prom_configs if p.get("name") in live_names]

            if not live_prom:
                logger.info("No live Prometheus instances in this cycle.")
            else:
                logger.info(
                    "%s live Prometheus instance(s) found. Proceeding to collect metrics.",
                    len(live_prom),
                )
                metrics = collect_prometheus_metrics(live_prom)
                ok = [m for m in metrics if not m.get("error")]
                failed = [m for m in metrics if m.get("error")]
                logger.info(
                    "Collected %s metric sample(s), %s error(s) in this cycle.",
                    len(ok),
                    len(failed),
                )
                self.print_gathered_metrics(ok)
                self.save_metrics_to_json(ok, str(self.output_path), max_records)

            time.sleep(interval)

    def main(self):
        logger.info("Starting Prometheus Reader")

        if self.args.docker:
            logger.info(
                "Running inside Docker, so only looking for config in %s/custom/",
                self.root_dir,
            )
            config_path = Path(self.root_dir, "custom", self.args.config)
        else:
            config_path = Path(self.args.config)

        config_manager = ConfigManager(config_path)

        logger.info("Loaded configuration: %s", config_manager.config)

        prom_results = check_prometheus_connections(
            config_manager.config.get("prometheus", [])
        )
        for result in prom_results:
            if result["is_live"]:
                logger.info("Prometheus %s is live.", result["name"])
            else:
                logger.warning(
                    "Prometheus %s is not reachable. status=%s error=%s",
                    result["name"],
                    result["status_code"],
                    result["error"],
                )

        query_results = check_prometheus_queries(
            config_manager.config.get("prometheus", [])
        )
        for result in query_results:
            if result["has_queries"]:
                logger.info(
                    "Prometheus %s has %s query families defined with %s total metrics.",
                    result["name"],
                    result["n_queries"],
                    result["n_metrics"],
                )
            else:
                logger.warning(
                    "Prometheus %s has no queries defined. error=%s",
                    result["name"],
                    result["error"],
                )

        logger.info("Finished checking Prometheus instances.")

        self.start_collection_job(config_manager)


if __name__ == "__main__":
    reader = Reader(None)
    reader.main()

import logging
from typing import Any, Dict, List, Optional

import requests


logger = logging.getLogger(__name__)


def check_prometheus_connections(
    prometheus_targets: List[Dict[str, Any]], timeout: int = 5
) -> List[Dict[str, Any]]:
    """Check whether each configured Prometheus base URL is reachable."""

    results = []

    for prom in prometheus_targets:
        name = prom.get("name", "unknown")
        url = prom.get("url", "")
        logger.info("Checking connectivity for Prometheus %s at %s", name, url)
        try:
            response = requests.get(url, timeout=timeout)
            is_live = response.status_code == 200

            if is_live:
                logger.info("Prometheus %s is live at %s", name, url)
            else:
                logger.warning(
                    "Prometheus %s returned status %s at %s",
                    name,
                    response.status_code,
                    url,
                )

            results.append(
                {
                    "name": name,
                    "url": url,
                    "is_live": is_live,
                    "status_code": response.status_code,
                    "error": None,
                }
            )

        except Exception as exc:
            logger.error("Error connecting to Prometheus %s at %s: %s", name, url, exc)
            results.append(
                {
                    "name": name,
                    "url": url,
                    "is_live": False,
                    "status_code": None,
                    "error": str(exc),
                }
            )

    return results


def check_prometheus_queries(prometheus_configs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Summarize query-family configuration for each Prometheus target."""

    results = []

    for prom in prometheus_configs:
        prom_name = prom.get("name", "unknown")
        queries = prom.get("queries", [])

        if not queries:
            logger.warning(
                "Prometheus %s has no queries defined in the configuration.",
                prom_name,
            )
            results.append(
                {
                    "name": prom_name,
                    "has_queries": False,
                    "error": "No queries defined",
                }
            )
        else:
            total_metrics = 0
            logger.info("Prometheus %s has %s query families defined.", prom_name, len(queries))
            for q in queries:
                query_name = q.get("name", "unknown")
                metrics = q.get("metrics", [])
                total_metrics += len(metrics)
                logger.info(
                    "Prometheus %s query family %s has %s metrics.",
                    prom_name,
                    query_name,
                    len(metrics),
                )

            results.append(
                {
                    "name": prom_name,
                    "has_queries": True,
                    "error": None,
                    "n_queries": len(queries),
                    "n_metrics": total_metrics,
                    "queries": queries,
                }
            )
    return results


def collect_prometheus_metrics(
    live_prometheus: List[Dict[str, Any]],
    queries_config: Optional[List[Dict[str, Any]]] = None,
    timeout: int = 10,
) -> List[Dict[str, Any]]:
    """Run configured instant queries and normalize Prometheus samples."""

    results = []
    top_level_queries = queries_config or []
    logger.info(
        "Collecting metrics from %s live Prometheus instance(s) using %s top-level query set(s).",
        len(live_prometheus),
        len(top_level_queries),
    )
    logger.info("Live Prometheus instances: %s", [p.get("name") for p in live_prometheus])

    for prom in live_prometheus:
        prom_name = prom.get("name", "unknown")
        prom_url = (prom.get("url", "") or "").rstrip("/")
        logger.info("Collecting from Prometheus %s at %s", prom_name, prom_url)

        if top_level_queries:
            # Support external query list format: each item targets a prometheus by name.
            prom_queries = [q for q in top_level_queries if q.get("prometheus") == prom_name]
        else:
            # Support embedded query families under each prometheus item (current conf.yaml format).
            prom_queries = prom.get("queries", [])

        logger.info(
            "Prometheus %s has %s query families to process.",
            prom_name,
            len(prom_queries),
        )

        for query_family in prom_queries:
            family_name = query_family.get("name", "unknown_family")
            metrics = query_family.get("metrics", [])
            logger.info(
                "Prometheus %s query family %s has %s metrics to collect.",
                prom_name,
                family_name,
                len(metrics),
            )

            for metric_item in metrics:
                if isinstance(metric_item, str):
                    metric_name = metric_item
                    expr = metric_item
                else:
                    metric_name = metric_item.get("name", metric_item.get("query", "unknown_metric"))
                    expr = metric_item.get("query", metric_name)

                logger.info(
                    "Collecting metric %s from Prometheus %s using family %s.",
                    metric_name,
                    prom_name,
                    family_name,
                )

                endpoint = f"{prom_url}/api/v1/query"

                try:
                    resp = requests.get(endpoint, params={"query": expr}, timeout=timeout)
                    resp.raise_for_status()
                    payload = resp.json()

                    if payload.get("status") != "success":
                        results.append(
                            {
                                "prometheus": prom_name,
                                "query_family": family_name,
                                "metric_name": metric_name,
                                "query": expr,
                                "value": None,
                                "timestamp": None,
                                "labels": {},
                                "error": payload.get("error", "query_failed"),
                            }
                        )
                        continue

                    data = payload.get("data", {}).get("result", [])
                    if not data:
                        results.append(
                            {
                                "prometheus": prom_name,
                                "query_family": family_name,
                                "metric_name": metric_name,
                                "query": expr,
                                "value": None,
                                "timestamp": None,
                                "labels": {},
                                "error": None,
                            }
                        )
                        continue

                    for sample in data:
                        point = sample.get("value", [None, None])
                        ts = point[0] if len(point) > 0 else None
                        val = point[1] if len(point) > 1 else None
                        results.append(
                            {
                                "prometheus": prom_name,
                                "query_family": family_name,
                                "metric_name": metric_name,
                                "query": expr,
                                "value": val,
                                "timestamp": ts,
                                "labels": sample.get("metric", {}),
                                "error": None,
                            }
                        )

                except Exception as exc:
                    logger.warning(
                        "Failed to collect metric %s from Prometheus %s: %s",
                        metric_name,
                        prom_name,
                        exc,
                    )
                    results.append(
                        {
                            "prometheus": prom_name,
                            "query_family": family_name,
                            "metric_name": metric_name,
                            "query": expr,
                            "value": None,
                            "timestamp": None,
                            "labels": {},
                            "error": str(exc),
                        }
                    )

    return results

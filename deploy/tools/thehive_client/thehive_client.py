"""TheHive v5 API client — stdlib only, no external dependencies.

Covers the operations used across SAND5G automation:
  - user context check
  - case CRUD
  - case tasks
  - case observables (IoC / artefacts)
  - alerts

Designed to work from demo scripts, the portal runner, and CI pipelines
without requiring requests or httpx in the call site.
"""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import urlencode


# ── exceptions ─────────────────────────────────────────────────────────────────

class TheHiveError(Exception):
    """Raised when TheHive returns a non-2xx response or is unreachable."""

    def __init__(self, message: str, status: int | None = None, body: str = ""):
        super().__init__(message)
        self.status = status
        self.body = body

    def __str__(self) -> str:
        base = super().__str__()
        if self.status:
            return f"HTTP {self.status}: {base}"
        return base


# ── client ─────────────────────────────────────────────────────────────────────

class TheHiveClient:
    """Minimal TheHive v5 client.

    Parameters
    ----------
    base_url:
        TheHive base URL, e.g. ``http://thehive:9000`` or
        ``http://10.1.6.162:9000``.
    api_token:
        Bearer token. Set via the TheHive user management UI under
        *API key* or use a service-account token.
    timeout:
        Per-request timeout in seconds (default 30).
    verify_tls:
        Set ``False`` to skip TLS certificate verification for
        self-signed certs on internal deployments.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:9000",
        api_token: str | None = None,
        timeout: int = 30,
        verify_tls: bool = True,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token
        self.timeout = timeout
        self._ssl_ctx: ssl.SSLContext | None = None
        if not verify_tls:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            self._ssl_ctx = ctx

    # ── low-level ─────────────────────────────────────────────────────────────

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        h: dict[str, str] = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.api_token:
            h["Authorization"] = f"Bearer {self.api_token}"
        if extra:
            h.update(extra)
        return h

    def _request(
        self,
        method: str,
        path: str,
        *,
        payload: Any | None = None,
        query: dict[str, str] | None = None,
    ) -> Any:
        url = self.base_url + path
        if query:
            url += "?" + urlencode(query)
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(
            url, data=data, headers=self._headers(), method=method
        )
        try:
            with urllib.request.urlopen(
                req, timeout=self.timeout, context=self._ssl_ctx
            ) as resp:
                body = resp.read()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as exc:
            body_text = exc.read().decode(errors="replace")
            raise TheHiveError(body_text[:400], status=exc.code, body=body_text) from exc
        except urllib.error.URLError as exc:
            raise TheHiveError(f"Connection failed: {exc.reason}") from exc

    # ── user ──────────────────────────────────────────────────────────────────

    def get_current_user(self) -> dict[str, Any]:
        """Return the authenticated user profile (good connectivity check)."""
        return self._request("GET", "/api/v1/user/current")

    # ── cases ─────────────────────────────────────────────────────────────────

    def create_case(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Create a case. Returns the created case dict including ``_id``."""
        return self._request("POST", "/api/v1/case", payload=payload)

    def get_case(self, case_id: str) -> dict[str, Any]:
        """Fetch a single case by its ``_id`` or numeric ``caseId``."""
        return self._request("GET", f"/api/v1/case/{case_id}")

    def update_case(self, case_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Patch a case (status, assignee, custom fields, …)."""
        return self._request("PATCH", f"/api/v1/case/{case_id}", payload=payload)

    def close_case(self, case_id: str, summary: str = "Closed by automation") -> dict[str, Any]:
        """Convenience: resolve and close a case."""
        return self.update_case(case_id, {"status": "Resolved", "summary": summary})

    # ── tasks ─────────────────────────────────────────────────────────────────

    def create_task(self, case_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Add a task to a case."""
        return self._request("POST", f"/api/v1/case/{case_id}/task", payload=payload)

    def complete_task(self, task_id: str) -> dict[str, Any]:
        """Mark a task as Completed."""
        return self._request("PATCH", f"/api/v1/task/{task_id}", payload={"status": "Completed"})

    # ── observables ───────────────────────────────────────────────────────────

    def add_observable(self, case_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Attach an observable (IoC / artefact) to a case.

        Minimal payload::

            {"dataType": "other", "data": "some-value", "message": "context"}
        """
        return self._request("POST", f"/api/v1/case/{case_id}/observable", payload=payload)

    # ── alerts ────────────────────────────────────────────────────────────────

    def create_alert(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Create an alert (may be promoted to a case later)."""
        return self._request("POST", "/api/v1/alert", payload=payload)

    def promote_alert(self, alert_id: str) -> dict[str, Any]:
        """Promote an alert to a case."""
        return self._request("POST", f"/api/v1/alert/{alert_id}/case")


# ── SAND5G case builder ────────────────────────────────────────────────────────

_DEFAULT_TAGS = ["sand5g", "spa-suite", "sbom", "automated"]

_SEVERITY = {"low": 1, "medium": 2, "high": 3, "critical": 4}
_TLP      = {"white": 0, "green": 1, "amber": 2, "red": 3}
_PAP      = {"white": 0, "green": 1, "amber": 2, "red": 3}


def build_spa_case(
    *,
    job_id: str,
    spa_owner_id: str,
    spa_project_id: str,
    spa_org_id: str,
    sbom_format: str | None = None,
    sbom_artifact_id: str | None = None,
    upload_response: dict[str, Any] | None = None,
    extra_tags: list[str] | None = None,
    severity: str = "medium",
    tlp: str = "amber",
    pap: str = "amber",
    title: str | None = None,
) -> dict[str, Any]:
    """Build a TheHive case payload for a SAND5G SPA Suite SBOM upload job.

    Parameters
    ----------
    job_id:
        The UID of the job that requested this SPA operation (portal job UUID
        or a generated UUID in standalone demo mode).
    spa_owner_id:
        The Keycloak ``sub`` claim extracted from the SPA access token.
    spa_project_id / spa_org_id:
        SPA Suite project and organisation numeric IDs.
    """
    tags = list(_DEFAULT_TAGS)
    if extra_tags:
        tags.extend(extra_tags)

    desc_lines = [
        "SAND5G automated SBOM upload to SPA Suite.",
        "",
        f"| Field | Value |",
        f"|---|---|",
        f"| **Job UID** | `{job_id}` |",
        f"| **SPA owner ID** | `{spa_owner_id}` |",
        f"| **SPA project** | `{spa_project_id}` (org `{spa_org_id}`) |",
    ]
    if sbom_format:
        desc_lines.append(f"| **SBOM format** | `{sbom_format}` |")
    if sbom_artifact_id:
        desc_lines.append(f"| **SBOM artifact ID** | `{sbom_artifact_id}` |")
    if upload_response:
        desc_lines.append(f"| **Upload response** | `{json.dumps(upload_response)}` |")

    return {
        "title": title or f"SAND5G SPA upload — job {job_id[:8]}",
        "description": "\n".join(desc_lines),
        "severity": _SEVERITY.get(severity, 2),
        "tlp": _TLP.get(tlp, 2),
        "pap": _PAP.get(pap, 2),
        "tags": tags,
    }

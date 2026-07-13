# UPAT SAND5G Automations

## Description of the SAND5G Project

5G -and beyond- networks provide a strong foundation for EU's digital transformation and are becoming one of the Union's key assets to compete in the global market.

Securing 5G networks and the services running on top of them requires high quality technical security solutions and also strong collaboration at the operational level.

https://sand5g-project.eu

<img src="https://sand5g-project.eu/wp-content/uploads/2024/06/SAND5G-logo-600x137.png" alt="SAND5G" width="300" height="68">




This repository collects deployment assets, demo helpers, documentation, academic material, and training labs used around the SAND5G work.

## Project Index

### `deploy/`

Runtime assets for the tools.

- `deploy/stacks/core/docker-compose.yml`: host Docker Compose stack for Snort, Suricata, and FileAgent.
- `deploy/gateway/nginx/`: reverse proxy configuration for exposing tool UIs and APIs under path prefixes.
- `deploy/tools/`: standalone tool deployments such as Hive, SBOMPY, Snort, Suricata, OpenVAS, Prometheus, and helper scripts.


## Notes On Shared Docker Networking

Several services attach to an external Docker network named `sand5g_proxy`, including:

- `deploy/gateway/nginx/docker-compose.yml`
- `deploy/stacks/core/docker-compose.yml`
- `deploy/tools/hive/docker-compose.yml`
- `deploy/tools/sbompy/docker-compose.yml`

Create it before starting those services if it does not already exist:

```bash
docker network inspect sand5g_proxy >/dev/null 2>&1 || docker network create sand5g_proxy
```

<!--
---
title: "Data Science Infrastructure Reference"
description: "COSMOS execution on ML01, pgsql03 access and historical cluster notes"
author: "VintageDon"
date: "2026-12-26"
version: "1.2"
status: "Active"
tags:
  - type: reference
  - domain: infrastructure
  - tech: [postgresql, neo4j, kubernetes, gpu]
---
-->

# Data Infrastructure Reference

## COSMOS runtime

ML01 runs the analysis. The Samsung enterprise NVMe holds the immutable
catalog and its manifest in separate trees beside the dedicated P2R-07 work
root. ORICO holds read-mostly inputs. See the [placement requirements](../configs/README.md#ml01-placement).

The research service is **pgsql03** (VM 2009, PostgreSQL 19, 12 vCPUs,
48 GiB RAM). Compare the effective analyst host and port with the
`p2r07` values in [data_paths.yaml](../configs/data_paths.yaml). Use
the [local analyst handoff](../configs/README.md#analyst-access) for
`cosmos2025_v11_ro`. Keep the legacy environment variable names.
Do not source a global environment or use an administrator for analysis.

## Historical cluster notes

The following January 2026 examples describe other services. Use the
[current project state](project-state.md) for COSMOS host selection.

### Other VMs in the earlier inventory

| VMID | Hostname | OS | IP | vCPU | RAM | Storage | Purpose |
|------|----------|----|----|------|-----|---------|---------|
| 2012 | radio-pgsql02 | Ubuntu 24.04 | 10.25.20.16 | 4 | 16G | 100G | Application PostgreSQL (Gitea, local apps) |
| 2005 | radio-gpu01 | Ubuntu 24.04 | 10.25.20.10 | 12 | 48G | 100G | Data science / ML VM (A4000 GPU) |
| 2018 | radio-neo4j01 | Ubuntu 24.04 | 10.25.20.21 | 6 | 24G | 250G | Graph database |
| 2016 | radio-mongo01 | Ubuntu 24.04 | 10.25.20.18 | 2 | 4G | 100G | Document database (available, unused) |
| 2003 | radio-dfdb01 | Ubuntu 24.04 | 10.25.20.23 | 4 | 8G | — | DragonFlyDB |
| 2011 | radio-fs02 | Server 2025 | 10.25.20.15 | 4 | 6G | 125G | Windows SMB (ML data shares, DESIVAST parquets) |
| 2007 | radio-fs01 | Ubuntu 24.04 | 10.25.20.11 | 2 | 6G | 1TB | NFS server (available, unused) |
| 3001 | radio-k8s01 | Ubuntu 24.04 | 10.25.20.4 | 12 | 48G | 1TB | Kubernetes primary node |
| 2006 | radio-agents01 | Ubuntu 24.04 | 10.25.20.20 | 8 | 32G | 200G | AI agents, MetaMCP, monitoring stack |

---

### Neo4j

```python
from neo4j import GraphDatabase

driver = GraphDatabase.driver(
    f"bolt://{os.getenv('NEO4J_HOST')}:{os.getenv('NEO4J_PORT')}",
    auth=(os.getenv('NEO4J_USER'), os.getenv('NEO4J_PASSWORD'))
)
```

### GPU Processing

SSH access for remote execution or use Ollama endpoint directly:

```python
import requests

response = requests.post(
    f"{os.getenv('OLLAMA_ENDPOINT')}/api/generate",
    json={"model": "llama3", "prompt": "..."}
)
```

---

### Processing Patterns

Default batch processing configuration from env:

| Variable | Value | Description |
|----------|-------|-------------|
| `BATCH_SIZE` | 10000 | Records per batch |
| `MAX_WORKERS` | 4 | Parallel workers |
| `ML_PROCESSING_MODE` | remote_gpu | Offload ML to gpu01 |

---

### Monitoring

Logs and metrics from all data science VMs route to radio-agents01's monitoring stack (Prometheus/Loki/Grafana) with 7-day retention.

---

## Related

| Document | Relationship |
|----------|--------------|
| [docs/](README.md) | Parent directory |
| [Proxmox Astronomy Lab](https://github.com/vintagedon/proxmox-astronomy-lab) | Full infrastructure documentation |

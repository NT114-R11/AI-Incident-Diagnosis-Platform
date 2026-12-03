
from datetime import datetime, timezone
from typing import Any
import asyncio

from app.collectors.prometheus.client import PrometheusClient
from app.collectors.prometheus.queries import (
    CPU_USAGE_QUERY,
    MEMORY_USAGE_QUERY,
    CONTAINER_RESTARTS_QUERY,
    POD_PHASE_QUERY,
    CONTAINER_WAITING_QUERY,
    NETWORK_RECEIVE_RATE_QUERY,
    NODE_CONDITION_QUERY,
    NODE_FILESYSTEM_AVAIL_RATIO_QUERY,
    DEPLOYMENT_REPLICAS_AVAILABLE_QUERY,
    PVC_STATUS_PHASE_QUERY,
)


class PrometheusCollector:
    NAMESPACE = "voting-app"

    def __init__(self, client: PrometheusClient | None = None):
        self.client = client or PrometheusClient()

    async def collect(self) -> dict[str, Any]:
        (
            cpu,
            memory,
            restarts,
            phases,
            waiting,
            network_rx,
            node_conditions,
            node_fs_avail,
            deployment_replicas,
            pvc_phases,
        ) = await asyncio.gather(
            self.client.query(CPU_USAGE_QUERY),
            self.client.query(MEMORY_USAGE_QUERY),
            self.client.query(CONTAINER_RESTARTS_QUERY),
            self.client.query(POD_PHASE_QUERY),
            self.client.query(CONTAINER_WAITING_QUERY),
            self.client.query(NETWORK_RECEIVE_RATE_QUERY),
            self.client.query(NODE_CONDITION_QUERY),
            self.client.query(NODE_FILESYSTEM_AVAIL_RATIO_QUERY),
            self.client.query(DEPLOYMENT_REPLICAS_AVAILABLE_QUERY),
            self.client.query(PVC_STATUS_PHASE_QUERY),
        )

        return {
            "source": "prometheus",
            "namespace": self.NAMESPACE,
            "collected_at": datetime.now(timezone.utc).isoformat(),
            "metrics": {
                "cpu": cpu,
                "memory": memory,
                "restarts": restarts,
                "pod_phases": phases,
                "waiting": waiting,
                "network_rx": network_rx,
                "node_conditions": node_conditions,
                "node_fs_avail": node_fs_avail,
                "deployment_replicas": deployment_replicas,
                "pvc_phases": pvc_phases,
            },
        }

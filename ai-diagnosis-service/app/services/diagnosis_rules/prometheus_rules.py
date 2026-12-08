from app.schemas.diagnosis import DiagnosisFinding
from app.schemas.incident_context import IncidentContext


def detect_high_cpu(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident

    prometheus = context.evidence.get("prometheus", {})
    metrics = prometheus.get("metrics", {})
    cpu_metrics = metrics.get("cpu", {}).get("result", [])

    findings = []

    for item in cpu_metrics:
        metric = item.get("metric", {})

        if metric.get("namespace") != incident.namespace:
            continue

        if incident.pod and metric.get("pod") != incident.pod:
            continue

        value = item.get("value", [])

        if len(value) < 2:
            continue

        try:
            cpu_usage = float(value[1])
        except (TypeError, ValueError):
            continue

        if cpu_usage < 0.8:
            continue

        pod_name = metric.get("pod")
        container_name = metric.get("container")

        findings.append(
            DiagnosisFinding(
                rule_id="HIGH_CPU",
                category="high_cpu",
                title="Container CPU usage is high",
                description=(
                    f"Container '{container_name}' in Pod "
                    f"'{pod_name}' is using {cpu_usage:.3f} CPU cores, "
                    "which meets or exceeds the 0.8 core threshold."
                ),
                severity="high",
                confidence=0.90,
                evidence_refs=[
                    f"prometheus.metrics.cpu.{pod_name}.{container_name}"
                ],
            )
        )

    return findings



def detect_high_memory(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident

    prometheus = context.evidence.get("prometheus", {})
    metrics = prometheus.get("metrics", {})
    memory_metrics = metrics.get("memory", {}).get("result", [])

    findings = []

    threshold_bytes = 512 * 1024 * 1024

    for item in memory_metrics:
        metric = item.get("metric", {})

        if metric.get("namespace") != incident.namespace:
            continue

        if incident.pod and metric.get("pod") != incident.pod:
            continue

        value = item.get("value", [])

        if len(value) < 2:
            continue

        try:
            memory_usage = float(value[1])
        except (TypeError, ValueError):
            continue

        if memory_usage < threshold_bytes:
            continue

        pod_name = metric.get("pod")
        container_name = metric.get("container")
        memory_mib = memory_usage / (1024 * 1024)

        findings.append(
            DiagnosisFinding(
                rule_id="HIGH_MEMORY",
                category="high_memory",
                title="Container memory usage is high",
                description=(
                    f"Container '{container_name}' in Pod "
                    f"'{pod_name}' is using {memory_mib:.2f} MiB, "
                    "which meets or exceeds the 512 MiB threshold."
                ),
                severity="high",
                confidence=0.90,
                evidence_refs=[
                    f"prometheus.metrics.memory.{pod_name}.{container_name}"
                ],
            )
        )

    return findings

def detect_node_disk_low(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident
    if incident.namespace and incident.pod:
        return []

    metrics = context.evidence.get("prometheus", {}).get("metrics", {})
    fs_metrics = metrics.get("node_fs_avail", {}).get("result", [])
    findings = []

    for item in fs_metrics:
        metric = item.get("metric", {})
        value = item.get("value", [])
        if len(value) < 2:
            continue
        try:
            avail_ratio = float(value[1])
        except (TypeError, ValueError):
            continue

        if avail_ratio >= 0.15:
            continue

        instance = metric.get("instance", "unknown")
        findings.append(
            DiagnosisFinding(
                rule_id="NODE_DISK_LOW",
                category="node_disk_low",
                title="Node filesystem available space is low",
                description=(
                    f"Node '{instance}' has only {avail_ratio:.1%} available disk space "
                    "(below 15% threshold)."
                ),
                severity="high",
                confidence=0.90,
                evidence_refs=[f"prometheus.metrics.node_fs_avail.{instance}"],
            )
        )

    return findings


def detect_high_traffic_overload(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident
    metrics = context.evidence.get("prometheus", {}).get("metrics", {})
    net_metrics = metrics.get("network_rx", {}).get("result", [])
    findings = []

    threshold_bytes_per_sec = 1 * 1024 * 1024  # 1 MB/s

    for item in net_metrics:
        metric = item.get("metric", {})
        if incident.namespace and metric.get("namespace") != incident.namespace:
            continue
        if incident.pod and metric.get("pod") != incident.pod:
            continue

        value = item.get("value", [])
        if len(value) < 2:
            continue
        try:
            rx_rate = float(value[1])
        except (TypeError, ValueError):
            continue

        if rx_rate < threshold_bytes_per_sec:
            continue

        pod_name = metric.get("pod")
        mb_per_sec = rx_rate / (1024 * 1024)
        findings.append(
            DiagnosisFinding(
                rule_id="HIGH_TRAFFIC_OVERLOAD",
                category="high_traffic_overload",
                title="High inbound network traffic detected",
                description=(
                    f"Pod '{pod_name}' is receiving {mb_per_sec:.2f} MB/s "
                    "(exceeds 1.00 MB/s threshold)."
                ),
                severity="high",
                confidence=0.85,
                evidence_refs=[f"prometheus.metrics.network_rx.{pod_name}"],
            )
        )

    return findings


def detect_prometheus_issues(context: IncidentContext) -> list[DiagnosisFinding]:
    findings = []

    findings.extend(detect_high_cpu(context))
    findings.extend(detect_high_memory(context))
    findings.extend(detect_node_disk_low(context))
    findings.extend(detect_high_traffic_overload(context))

    return findings
from datetime import datetime, timezone
from uuid import uuid4

from app.schemas.incident_context import (
    EvidenceCollectionStatus,
    IncidentContext,
    IncidentContextIncident,
)
from app.services.diagnosis_rules.kubernetes_rules import detect_kubernetes_issues
from app.services.diagnosis_rules.prometheus_rules import detect_prometheus_issues
from app.services.evidence_validator import EvidenceValidator


def _build_context(
    *,
    namespace: str | None = "voting-app",
    pod: str | None = None,
    kubernetes: dict | None = None,
    prometheus: dict | None = None,
) -> IncidentContext:
    now = datetime.now(timezone.utc)
    return IncidentContext(
        incident=IncidentContextIncident(
            id=uuid4(),
            fingerprint="extended-rule-test",
            alert_name="TestAlert",
            namespace=namespace,
            pod=pod,
            severity="high",
            status="open",
            first_seen_at=now,
            last_seen_at=now,
        ),
        evidence={
            "kubernetes": kubernetes or {},
            "prometheus": prometheus or {},
        },
        collection_status=EvidenceCollectionStatus(
            prometheus="success" if prometheus else "failed",
            loki="failed",
            kubernetes="success" if kubernetes else "failed",
        ),
        collected_at=now,
    )


def test_detect_image_pull_and_config_errors():
    now = datetime.now(timezone.utc).isoformat()
    context = _build_context(
        pod="broken-pod",
        kubernetes={
            "collected_at": now,
            "pods": [
                {
                    "name": "broken-pod",
                    "namespace": "voting-app",
                    "phase": "Pending",
                    "conditions": [],
                    "containers": [
                        {
                            "name": "app",
                            "state": {
                                "type": "waiting",
                                "reason": "ImagePullBackOff",
                                "message": "Back-off pulling image",
                            },
                        },
                        {
                            "name": "sidecar",
                            "state": {
                                "type": "waiting",
                                "reason": "CreateContainerConfigError",
                                "message": "configmap not found",
                            },
                        },
                    ],
                }
            ],
            "events": [],
        },
    )

    findings = detect_kubernetes_issues(context)
    rule_ids = {f.rule_id for f in findings}
    assert "IMAGE_PULL_ERROR" in rule_ids
    assert "CONTAINER_CONFIG_ERROR" in rule_ids
    assert "POD_PENDING" in rule_ids


def test_detect_deployment_service_and_pvc_issues():
    now = datetime.now(timezone.utc).isoformat()
    context = _build_context(
        namespace="voting-app",
        pod=None,
        kubernetes={
            "collected_at": now,
            "pods": [],
            "events": [],
            "deployments": [
                {
                    "name": "diagnosis-replicas-broken",
                    "namespace": "voting-app",
                    "desired_replicas": 3,
                    "ready_replicas": 0,
                }
            ],
            "services": [
                {
                    "name": "diagnosis-broken-svc",
                    "namespace": "voting-app",
                    "selector": {"app": "missing"},
                    "ready_endpoints": 0,
                }
            ],
            "pvcs": [
                {
                    "name": "diagnosis-pending-pvc",
                    "namespace": "voting-app",
                    "phase": "Pending",
                    "storage_class": "non-existent-sc",
                }
            ],
        },
    )

    validation = EvidenceValidator().validate(context)
    assert validation.is_sufficient is True
    assert "kubernetes" in validation.matched_sources

    rule_ids = {f.rule_id for f in detect_kubernetes_issues(context)}
    assert "DEPLOYMENT_REPLICAS_MISMATCH" in rule_ids
    assert "SERVICE_NO_ENDPOINTS" in rule_ids
    assert "PVC_PENDING" in rule_ids


def test_detect_node_unschedulable_and_pressure():
    now = datetime.now(timezone.utc).isoformat()
    context = _build_context(
        namespace=None,
        pod=None,
        kubernetes={
            "collected_at": now,
            "nodes": [
                {
                    "name": "kind-worker",
                    "unschedulable": True,
                    "conditions": [
                        {"type": "Ready", "status": "False", "reason": "KubeletNotReady"},
                        {"type": "DiskPressure", "status": "True", "message": "low disk"},
                    ],
                }
            ],
        },
    )

    validation = EvidenceValidator().validate(context)
    assert validation.is_sufficient is True

    rule_ids = {f.rule_id for f in detect_kubernetes_issues(context)}
    assert "NODE_UNSCHEDULABLE" in rule_ids
    assert "NODE_NOT_READY" in rule_ids
    assert "NODE_DISKPRESSURE" in rule_ids


def test_detect_prometheus_node_disk_low_and_traffic_overload():
    ts = datetime.now(timezone.utc).timestamp()
    context = _build_context(
        namespace=None,
        pod=None,
        prometheus={
            "metrics": {
                "node_fs_avail": {
                    "result": [
                        {"metric": {"instance": "worker-1:9100"}, "value": [ts, "0.08"]}
                    ]
                },
                "network_rx": {
                    "result": [
                        {
                            "metric": {"namespace": "voting-app", "pod": "vote-123"},
                            "value": [ts, str(8 * 1024 * 1024)],
                        }
                    ]
                },
            }
        },
    )

    validation = EvidenceValidator().validate(context)
    assert validation.is_sufficient is True

    rule_ids = {f.rule_id for f in detect_prometheus_issues(context)}
    assert "NODE_DISK_LOW" in rule_ids
    assert "HIGH_TRAFFIC_OVERLOAD" in rule_ids

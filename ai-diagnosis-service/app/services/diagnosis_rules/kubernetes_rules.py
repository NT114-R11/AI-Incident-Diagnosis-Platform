from app.schemas.diagnosis import DiagnosisFinding
from app.schemas.incident_context import IncidentContext

def detect_pod_crash_loop(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident

    kubernetes = context.evidence.get("kubernetes", {})
    pods = kubernetes.get("pods", [])

    findings = []

    for pod in pods:
        if pod.get("namespace") != incident.namespace:
            continue

        if incident.pod and pod.get("name") != incident.pod:
            continue

        for container in pod.get("containers", []):
            state = container.get("state") or {}

            if (
                state.get("type") != "waiting"
                or state.get("reason") != "CrashLoopBackOff"
            ):
                continue

            findings.append(
                DiagnosisFinding(
                    rule_id="POD_CRASH_LOOP",
                    category="pod_crash_loop",
                    title="Pod is in CrashLoopBackOff",
                    description=(
                        f"Container '{container.get('name')}' "
                        f"in Pod '{pod.get('name')}' is in "
                        "CrashLoopBackOff state. "
                        f"Reason: {state.get('message') or 'Not provided'}"
                    ),
                    severity="critical",
                    confidence=0.95,
                    evidence_refs=[
                        f"kubernetes.pods.{pod.get('name')}"
                    ],
                )
            )

    return findings


def detect_pod_oom_killed(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident

    kubernetes = context.evidence.get("kubernetes", {})
    pods = kubernetes.get("pods", [])

    findings = []

    for pod in pods:
        if pod.get("namespace") != incident.namespace:
            continue

        if incident.pod and pod.get("name") != incident.pod:
            continue

        for container in pod.get("containers", []):
            states = [
                container.get("state") or {},
                container.get("last_state") or {},
            ]

            oom_state = next(
                (
                    state
                    for state in states
                    if state.get("type") == "terminated"
                    and state.get("reason") == "OOMKilled"
                ),
                None,
            )

            if oom_state is None:
                continue

            findings.append(
                DiagnosisFinding(
                    rule_id="POD_OOM_KILLED",
                    category="oom_killed",
                    title="Container was terminated by OOM Killer",
                    description=(
                        f"Container '{container.get('name')}' "
                        f"in Pod '{pod.get('name')}' was terminated "
                        "because it exceeded its memory limit. "
                        f"Exit code: {oom_state.get('exit_code')}"
                    ),
                    severity="critical",
                    confidence=0.99,
                    evidence_refs=[
                        f"kubernetes.pods.{pod.get('name')}"
                    ],
                )
            )

    return findings

def detect_pod_not_ready(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident

    kubernetes = context.evidence.get("kubernetes", {})
    pods = kubernetes.get("pods", [])

    findings = []

    for pod in pods:
        if pod.get("namespace") != incident.namespace:
            continue

        if incident.pod and pod.get("name") != incident.pod:
            continue

        ready_condition = next(
            (
                condition
                for condition in pod.get("conditions", [])
                if condition.get("type") == "Ready"
            ),
            None,
        )

        if ready_condition is None:
            continue

        if ready_condition.get("status") != "False":
            continue

        findings.append(
            DiagnosisFinding(
                rule_id="POD_NOT_READY",
                category="pod_not_ready",
                title="Pod is not Ready",
                description=(
                    f"Pod '{pod.get('name')}' is not Ready. "
                    f"Reason: {ready_condition.get('reason') or 'Not provided'}. "
                    f"Message: {ready_condition.get('message') or 'Not provided'}"
                ),
                severity="high",
                confidence=0.95,
                evidence_refs=[
                    f"kubernetes.pods.{pod.get('name')}.conditions"
                ],
            )
        )

    return findings

def detect_image_pull_errors(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident
    pods = context.evidence.get("kubernetes", {}).get("pods", [])
    findings = []

    for pod in pods:
        if pod.get("namespace") != incident.namespace:
            continue
        if incident.pod and pod.get("name") != incident.pod:
            continue

        for container in pod.get("containers", []):
            state = container.get("state") or {}
            reason = state.get("reason")
            if state.get("type") != "waiting" or reason not in (
                "ImagePullBackOff",
                "ErrImagePull",
                "InvalidImageName",
            ):
                continue

            findings.append(
                DiagnosisFinding(
                    rule_id="IMAGE_PULL_ERROR",
                    category="image_pull_error",
                    title=f"Container image pull failed ({reason})",
                    description=(
                        f"Container '{container.get('name')}' in Pod '{pod.get('name')}' "
                        f"is in {reason} state. Message: {state.get('message') or 'Not provided'}"
                    ),
                    severity="high",
                    confidence=0.95,
                    evidence_refs=[f"kubernetes.pods.{pod.get('name')}"],
                )
            )

    return findings


def detect_container_config_errors(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident
    pods = context.evidence.get("kubernetes", {}).get("pods", [])
    findings = []

    for pod in pods:
        if pod.get("namespace") != incident.namespace:
            continue
        if incident.pod and pod.get("name") != incident.pod:
            continue

        for container in pod.get("containers", []):
            state = container.get("state") or {}
            reason = state.get("reason")
            if state.get("type") != "waiting" or reason not in (
                "CreateContainerConfigError",
                "CreateContainerError",
            ):
                continue

            findings.append(
                DiagnosisFinding(
                    rule_id="CONTAINER_CONFIG_ERROR",
                    category="container_config_error",
                    title=f"Container configuration error ({reason})",
                    description=(
                        f"Container '{container.get('name')}' in Pod '{pod.get('name')}' "
                        f"failed to start due to {reason}. "
                        f"Message: {state.get('message') or 'Not provided'}"
                    ),
                    severity="high",
                    confidence=0.95,
                    evidence_refs=[f"kubernetes.pods.{pod.get('name')}"],
                )
            )

    return findings


def detect_pod_pending(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident
    k8s = context.evidence.get("kubernetes", {})
    pods = k8s.get("pods", [])
    events = k8s.get("events", [])
    findings = []

    for pod in pods:
        if pod.get("namespace") != incident.namespace:
            continue
        if incident.pod and pod.get("name") != incident.pod:
            continue
        if pod.get("phase") != "Pending":
            continue

        pod_name = pod.get("name")
        scheduling_events = [
            ev.get("message")
            for ev in events
            if ev.get("involved_object", {}).get("kind") == "Pod"
            and ev.get("involved_object", {}).get("name") == pod_name
            and ev.get("reason") in ("FailedScheduling", "FailedMount")
        ]
        detail = scheduling_events[0] if scheduling_events else "Pod is waiting to be scheduled."

        findings.append(
            DiagnosisFinding(
                rule_id="POD_PENDING",
                category="pod_pending",
                title="Pod is stuck in Pending phase",
                description=f"Pod '{pod_name}' is in Pending phase. Detail: {detail}",
                severity="high",
                confidence=0.90,
                evidence_refs=[f"kubernetes.pods.{pod_name}"],
            )
        )

    return findings


def detect_deployment_replica_mismatch(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident
    deployments = context.evidence.get("kubernetes", {}).get("deployments", [])
    findings = []

    for dep in deployments:
        if incident.namespace and dep.get("namespace") != incident.namespace:
            continue
        name = dep.get("name", "")
        if incident.pod and not incident.pod.startswith(f"{name}-"):
            continue

        desired = dep.get("desired_replicas", 0)
        ready = dep.get("ready_replicas", 0)
        if desired > 0 and ready < desired:
            findings.append(
                DiagnosisFinding(
                    rule_id="DEPLOYMENT_REPLICAS_MISMATCH",
                    category="replica_unavailable",
                    title="Deployment has unavailable replicas",
                    description=(
                        f"Deployment '{name}' has {ready}/{desired} ready replicas."
                    ),
                    severity="high",
                    confidence=0.90,
                    evidence_refs=[f"kubernetes.deployments.{name}"],
                )
            )

    return findings


def detect_service_no_endpoints(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident
    if incident.pod:
        return []

    services = context.evidence.get("kubernetes", {}).get("services", [])
    findings = []

    for svc in services:
        if incident.namespace and svc.get("namespace") != incident.namespace:
            continue
        if not svc.get("selector"):
            continue
        if svc.get("ready_endpoints", 0) == 0:
            svc_name = svc.get("name")
            findings.append(
                DiagnosisFinding(
                    rule_id="SERVICE_NO_ENDPOINTS",
                    category="service_no_endpoints",
                    title="Service has no ready endpoints",
                    description=(
                        f"Service '{svc_name}' in namespace '{svc.get('namespace')}' "
                        f"has 0 ready endpoints (selector={svc.get('selector')})."
                    ),
                    severity="high",
                    confidence=0.90,
                    evidence_refs=[f"kubernetes.services.{svc_name}"],
                )
            )

    return findings


def detect_pvc_pending(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident
    k8s = context.evidence.get("kubernetes", {})
    pvcs = k8s.get("pvcs", [])
    pods = k8s.get("pods", [])
    has_pending_pod = any(
        p.get("phase") == "Pending"
        and (not incident.pod or p.get("name") == incident.pod)
        for p in pods
    )
    if incident.pod and not has_pending_pod:
        return []

    findings = []
    for pvc in pvcs:
        if incident.namespace and pvc.get("namespace") != incident.namespace:
            continue
        if pvc.get("phase") == "Pending":
            pvc_name = pvc.get("name")
            findings.append(
                DiagnosisFinding(
                    rule_id="PVC_PENDING",
                    category="storage_pvc_pending",
                    title="PersistentVolumeClaim is stuck in Pending",
                    description=(
                        f"PVC '{pvc_name}' (storageClass='{pvc.get('storage_class')}') "
                        "is in Pending phase and cannot be bound."
                    ),
                    severity="high",
                    confidence=0.95,
                    evidence_refs=[f"kubernetes.pvcs.{pvc_name}"],
                )
            )

    return findings


def detect_node_issues(context: IncidentContext) -> list[DiagnosisFinding]:
    incident = context.incident
    k8s = context.evidence.get("kubernetes", {})
    nodes = k8s.get("nodes", [])
    pods = k8s.get("pods", [])

    relevant_nodes = None
    if incident.namespace:
        target_pods = [
            p for p in pods
            if p.get("namespace") == incident.namespace
            and (not incident.pod or p.get("name") == incident.pod)
        ]
        if any(p.get("phase") == "Pending" for p in target_pods):
            relevant_nodes = None
        else:
            relevant_nodes = {p.get("node") for p in target_pods if p.get("node")}

    findings = []
    for node in nodes:
        node_name = node.get("name")
        if relevant_nodes is not None and node_name not in relevant_nodes:
            continue

        if node.get("unschedulable"):
            findings.append(
                DiagnosisFinding(
                    rule_id="NODE_UNSCHEDULABLE",
                    category="node_not_ready",
                    title="Node is cordoned (Unschedulable)",
                    description=f"Node '{node_name}' is marked as unschedulable.",
                    severity="high",
                    confidence=0.95,
                    evidence_refs=[f"kubernetes.nodes.{node_name}"],
                )
            )

        for cond in node.get("conditions", []):
            ctype = cond.get("type")
            cstatus = cond.get("status")
            if ctype == "Ready" and cstatus != "True":
                findings.append(
                    DiagnosisFinding(
                        rule_id="NODE_NOT_READY",
                        category="node_not_ready",
                        title="Kubernetes Node is NotReady",
                        description=(
                            f"Node '{node_name}' Ready status is '{cstatus}'. "
                            f"Reason: {cond.get('reason') or 'Not provided'}"
                        ),
                        severity="critical",
                        confidence=0.95,
                        evidence_refs=[f"kubernetes.nodes.{node_name}"],
                    )
                )
            elif ctype in ("MemoryPressure", "DiskPressure", "PIDPressure") and cstatus == "True":
                findings.append(
                    DiagnosisFinding(
                        rule_id=f"NODE_{ctype.upper()}",
                        category="node_pressure",
                        title=f"Node experiencing {ctype}",
                        description=(
                            f"Node '{node_name}' reported {ctype}=True. "
                            f"Message: {cond.get('message') or 'Not provided'}"
                        ),
                        severity="critical",
                        confidence=0.95,
                        evidence_refs=[f"kubernetes.nodes.{node_name}"],
                    )
                )

    return findings


def detect_kubernetes_issues(context: IncidentContext) -> list[DiagnosisFinding]:
    findings = []

    findings.extend(detect_pod_crash_loop(context))
    findings.extend(detect_pod_oom_killed(context))
    findings.extend(detect_image_pull_errors(context))
    findings.extend(detect_container_config_errors(context))
    findings.extend(detect_pod_pending(context))
    findings.extend(detect_pod_not_ready(context))
    findings.extend(detect_deployment_replica_mismatch(context))
    findings.extend(detect_service_no_endpoints(context))
    findings.extend(detect_pvc_pending(context))
    findings.extend(detect_node_issues(context))

    return findings
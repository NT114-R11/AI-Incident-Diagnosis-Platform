
# Resource usage
CPU_USAGE_QUERY = """
rate(container_cpu_usage_seconds_total{
    namespace="voting-app",
    container!=""
}[5m])
"""

MEMORY_USAGE_QUERY = """
container_memory_working_set_bytes{
    namespace="voting-app",
    container!=""
}
"""

# Kubernetes container status
CONTAINER_RESTARTS_QUERY = """
kube_pod_container_status_restarts_total{
    namespace="voting-app"
}
"""

POD_PHASE_QUERY = """
kube_pod_status_phase{
    namespace="voting-app"
} == 1
"""

CONTAINER_WAITING_QUERY = """
kube_pod_container_status_waiting_reason{
    namespace="voting-app"
}
"""

# Network / Traffic load
NETWORK_RECEIVE_RATE_QUERY = """
sum by (namespace, pod) (
    rate(container_network_receive_bytes_total{
        namespace="voting-app"
    }[2m])
)
"""

# Node health & filesystem
NODE_CONDITION_QUERY = """
kube_node_status_condition{
    condition=~"Ready|MemoryPressure|DiskPressure|PIDPressure",
    status="true"
} == 1
"""

NODE_FILESYSTEM_AVAIL_RATIO_QUERY = """
node_filesystem_avail_bytes{
    mountpoint="/",
    fstype!="rootfs"
} / node_filesystem_size_bytes{
    mountpoint="/",
    fstype!="rootfs"
}
"""

# Deployment & Storage status
DEPLOYMENT_REPLICAS_AVAILABLE_QUERY = """
kube_deployment_status_replicas_available{
    namespace="voting-app"
}
"""

PVC_STATUS_PHASE_QUERY = """
kube_persistentvolumeclaim_status_phase{
    namespace="voting-app"
} == 1
"""

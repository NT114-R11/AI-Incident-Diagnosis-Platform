#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${NAMESPACE:-voting-app}"
TEST_POD="diagnosis-node-unschedulable-test"
ACTION="${1:-simulate}"

# Pick the first non-control-plane node if NODE_NAME is not provided
pick_worker_node() {
  kubectl get nodes --no-headers \
    | awk '$3 !~ /control-plane/ {print $1; exit}'
}

NODE_NAME="${NODE_NAME:-$(pick_worker_node)}"

if [[ -z "${NODE_NAME}" ]]; then
  echo "No worker node found. Set NODE_NAME explicitly if running single-node cluster."
  exit 1
fi

if [[ "${ACTION}" == "--recover" ]]; then
  echo "Recovering node '${NODE_NAME}' and cleaning up test pod..."
  kubectl uncordon "${NODE_NAME}" || true
  kubectl delete pod "${TEST_POD}" -n "${NAMESPACE}" --ignore-not-found
  echo "Recovery complete."
  exit 0
fi

echo "Cordoning worker node '${NODE_NAME}' (marking Unschedulable)..."
kubectl cordon "${NODE_NAME}"

echo "Creating pod '${TEST_POD}' pinned to '${NODE_NAME}' so it stays Pending..."
kubectl delete pod "${TEST_POD}" -n "${NAMESPACE}" --ignore-not-found >/dev/null 2>&1 || true

cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: ${TEST_POD}
  namespace: ${NAMESPACE}
  labels:
    purpose: diagnosis-testing
spec:
  nodeSelector:
    kubernetes.io/hostname: ${NODE_NAME}
  containers:
    - name: nginx
      image: nginx:alpine
EOF

echo "Done. Manual monitoring:"
echo "  kubectl get nodes"
echo "  kubectl describe node ${NODE_NAME}"
echo "  kubectl get pod ${TEST_POD} -n ${NAMESPACE}"
echo "Manual fix / recover:"
echo "  $0 --recover"

#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="${NAMESPACE:-voting-app}"
TARGET_SERVICE="${1:-vote}"
TARGET_PORT="${2:-8080}"
GENERATOR_POD="diagnosis-traffic-generator"

if [[ "${TARGET_SERVICE}" == "--stop" ]]; then
  echo "Stopping traffic generator pod in namespace ${NAMESPACE}..."
  kubectl delete pod "${GENERATOR_POD}" -n "${NAMESPACE}" --ignore-not-found
  echo "Traffic generator stopped."
  exit 0
fi

echo "Starting traffic spike against http://${TARGET_SERVICE}.${NAMESPACE}.svc.cluster.local:${TARGET_PORT} ..."
kubectl delete pod "${GENERATOR_POD}" -n "${NAMESPACE}" --ignore-not-found >/dev/null 2>&1 || true

kubectl run "${GENERATOR_POD}" \
  -n "${NAMESPACE}" \
  --image=busybox:1.36 \
  --restart=Never \
  --labels="purpose=diagnosis-testing" \
  -- /bin/sh -c "
    printf 'vote=a&pad=' > /tmp/payload
    dd if=/dev/zero bs=16384 count=1 2>/dev/null | tr '\0' 'x' >> /tmp/payload
    for i in \$(seq 1 16); do
      (while true; do wget -q -O /dev/null --post-file=/tmp/payload http://${TARGET_SERVICE}.${NAMESPACE}.svc.cluster.local:${TARGET_PORT}/ || true; done) &
    done
    wait
  "

echo "Traffic generator '${GENERATOR_POD}' started."
echo "Manual monitoring:"
echo "  kubectl logs -f deploy/${TARGET_SERVICE} -n ${NAMESPACE}"
echo "  kubectl get pods -n ${NAMESPACE}"
echo "Manual fix / stop:"
echo "  $0 --stop"

#!/usr/bin/env bash
# ==========================================================
# Join EC2 Worker Node into kubeadm Kubernetes Cluster
# Chạy trên Worker-1 và Worker-2:
#   sudo bash infra/ec2-k8s/scripts/join-worker.sh "<KUBEADM_JOIN_COMMAND>"
# Ví dụ:
#   sudo bash infra/ec2-k8s/scripts/join-worker.sh "kubeadm join 172.31.x.x:6443 --token ... --discovery-token-ca-cert-hash sha256:..."
# ==========================================================
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
JOIN_CMD="${1:-}"

if [[ -z "${JOIN_CMD}" ]]; then
  echo "Usage: sudo bash $0 \"kubeadm join <MASTER_PRIVATE_IP>:6443 --token <TOKEN> --discovery-token-ca-cert-hash sha256:<HASH>\"" >&2
  exit 1
fi

if ! command -v kubeadm >/dev/null 2>&1; then
  bash "${SCRIPT_DIR}/install-k8s-common.sh"
fi

echo "Joining Kubernetes cluster..."
eval "${JOIN_CMD}"

echo "Worker joined successfully! Verify on Master with: kubectl get nodes -o wide"

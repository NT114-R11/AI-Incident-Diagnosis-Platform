#!/usr/bin/env bash
# ==========================================================
# Bootstrap EC2 #1 (Kubernetes Control-Plane with kubeadm)
# Chạy trên máy EC2 Master:
#   sudo bash infra/ec2-k8s/scripts/bootstrap-master.sh
# ==========================================================
set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
POD_CIDR="${POD_CIDR:-10.244.0.0/16}"

log() { printf '\n[%s] %s\n' "$(date '+%H:%M:%S')" "$*"; }

get_imds() {
  local path="$1"
  local token
  token=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" \
    -H "X-aws-ec2-metadata-token-ttl-seconds: 21600" 2>/dev/null || true)
  if [[ -n "$token" ]]; then
    curl -s -H "X-aws-ec2-metadata-token: $token" \
      "http://169.254.169.254/latest/meta-data/${path}" 2>/dev/null || true
  else
    curl -s "http://169.254.169.254/latest/meta-data/${path}" 2>/dev/null || true
  fi
}

if ! command -v kubeadm >/dev/null 2>&1; then
  bash "${SCRIPT_DIR}/install-k8s-common.sh"
fi

PRIVATE_IP=$(get_imds "local-ipv4")
PUBLIC_IP=$(get_imds "public-ipv4")
[[ -n "${PRIVATE_IP}" ]] || PRIVATE_IP=$(hostname -I | awk '{print $1}')

log "Master Private IP: ${PRIVATE_IP} | Public IP: ${PUBLIC_IP:-N/A}"

if [[ ! -f /etc/kubernetes/admin.conf ]]; then
  log "Initializing Kubernetes control-plane with kubeadm..."
  EXTRA_SANS="${PRIVATE_IP}"
  if [[ -n "${PUBLIC_IP}" ]]; then
    EXTRA_SANS="${EXTRA_SANS},${PUBLIC_IP}"
  fi

  kubeadm init \
    --apiserver-advertise-address="${PRIVATE_IP}" \
    --apiserver-cert-extra-sans="${EXTRA_SANS}" \
    --pod-network-cidr="${POD_CIDR}"
else
  log "kubeadm already initialized (/etc/kubernetes/admin.conf exists), skipping init."
fi

for HOME_DIR in /root /home/ubuntu; do
  if [[ -d "${HOME_DIR}" ]]; then
    mkdir -p "${HOME_DIR}/.kube"
    cp /etc/kubernetes/admin.conf "${HOME_DIR}/.kube/config"
    chmod 600 "${HOME_DIR}/.kube/config"
  fi
done
if id ubuntu >/dev/null 2>&1; then
  chown -R ubuntu:ubuntu /home/ubuntu/.kube
fi
export KUBECONFIG=/etc/kubernetes/admin.conf

log "Installing Flannel CNI..."
kubectl apply -f https://github.com/flannel-io/flannel/releases/latest/download/kube-flannel.yml

log "Installing local-path-provisioner (default StorageClass for PVCs)..."
kubectl apply -f https://raw.githubusercontent.com/rancher/local-path-provisioner/master/deploy/local-path-storage.yaml
kubectl patch storageclass local-path \
  -p '{"metadata": {"annotations":{"storageclass.kubernetes.io/is-default-class":"true"}}}'

log "Installing Helm..."
if ! command -v helm >/dev/null 2>&1; then
  curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
fi

log "Adding Helm repositories..."
helm repo add nginx-stable https://helm.nginx.com/stable >/dev/null 2>&1 || true
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null 2>&1 || true
helm repo add grafana-community https://grafana-community.github.io/helm-charts >/dev/null 2>&1 || true
helm repo add grafana https://grafana.github.io/helm-charts >/dev/null 2>&1 || true
helm repo update

log "Installing NGINX Ingress Controller (NodePort 30080/30443)..."
helm upgrade --install nginx-ingress nginx-stable/nginx-ingress \
  --version 2.8.1 \
  --namespace nginx-ingress \
  --create-namespace \
  --set controller.service.type=NodePort \
  --set controller.service.externalTrafficPolicy=Cluster \
  --set controller.service.httpPort.nodePort=30080 \
  --set controller.service.httpsPort.nodePort=30443 \
  --skip-schema-validation \
  --timeout 5m || true

log "Installing ArgoCD..."
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply --server-side --force-conflicts -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

JOIN_CMD=$(kubeadm token create --print-join-command)

echo ""
echo "======================================================"
echo "  kubeadm Master Bootstrap Complete!"
echo "  Master Private IP : ${PRIVATE_IP}"
echo "  Master Public IP  : ${PUBLIC_IP:-N/A}"
echo ""
echo "  Run this command on Worker-1 and Worker-2 to join:"
echo ""
echo "  sudo ${JOIN_CMD}"
echo "======================================================"

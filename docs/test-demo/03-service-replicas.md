# Nhóm 03 – Lỗi Service & Replicas

Kịch bản kiểm tra lỗi ở tầng Deployment replicas và Kubernetes Service / Endpoints:

- **Scenario 06** – Service & Replicas Broken (`DEPLOYMENT_REPLICAS_MISMATCH` / `POD_PENDING`)

---

## Scenario 06 – Service & Replicas Broken

**File:** `k8s/test-scenarios/service-replicas-broken.yaml`  
**Alert:** `DEPLOYMENT_REPLICAS_MISMATCH` / `POD_PENDING`  
**Detection:** Prometheus

### Mục tiêu
Mô phỏng Deployment thiếu replicas (`0/3` ready do yêu cầu memory quá lớn) và Service trỏ sai `selector` dẫn đến `0 endpoints`.

### Thực hiện & Manual Monitoring

1. Tạo sự cố:

```bash
kubectl apply -f k8s/test-scenarios/service-replicas-broken.yaml
```

2. Manual monitoring (người quản trị tự kiểm tra trước khi đối chiếu AI):

```bash
kubectl get deploy,svc,endpoints -n voting-app
kubectl describe deploy diagnosis-replicas-broken -n voting-app
kubectl describe svc diagnosis-broken-svc -n voting-app
```

3. Kiểm tra alert `DEPLOYMENT_REPLICAS_MISMATCH` / `POD_PENDING`, đối chiếu rule-based findings (`DEPLOYMENT_REPLICAS_MISMATCH`, `SERVICE_NO_ENDPOINTS`) và gợi ý của Gemini trên Telegram.

### Manual Fix & Cleanup

```bash
kubectl delete -f k8s/test-scenarios/service-replicas-broken.yaml
```

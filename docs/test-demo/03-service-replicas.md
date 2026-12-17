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

---

## Scenario 11 – Network / Service Port Mismatch (`Connection Refused`)

**File:** `k8s/test-scenarios/network-service-mismatch.yaml`  
**Alert:** `APPLICATION_ERROR`  
**Detection:** Loki Ruler + Kubernetes Collector

### Mục tiêu
Mô phỏng lỗi kết nối mạng giữa các microservice trong Kubernetes: `diagnosis-net-server` và `diagnosis-net-client` đều `Running` bình thường, nhưng `Service diagnosis-net-svc` cấu hình sai `targetPort: 9999` (trong khi `nginx` nghe ở port `80`), khiến client bị `Connection refused`.

### Thực hiện & Manual Monitoring

1. Tạo sự cố:

```bash
kubectl apply -f k8s/test-scenarios/network-service-mismatch.yaml
kubectl get pods,svc,endpoints -n voting-app -l purpose=diagnosis-testing
```

2. Manual monitoring:

```bash
kubectl logs -n voting-app diagnosis-net-client --tail=10
kubectl describe svc diagnosis-net-svc -n voting-app
```

3. Kiểm tra Telegram xem `APPLICATION_ERROR` + Gemini có chỉ ra lỗi kết nối tới `diagnosis-net-svc:80` và gợi ý kiểm tra `Service` / `targetPort` không.

### Manual Fix & Cleanup

Thử tự tay fix bằng cách sửa `targetPort` của `diagnosis-net-svc` về `80` rồi xem log client hết lỗi:

```bash
kubectl patch svc diagnosis-net-svc -n voting-app --type='json' \
  -p='[{"op": "replace", "path": "/spec/ports/0/targetPort", "value": 80}]'
kubectl logs -n voting-app diagnosis-net-client --tail=5
```

Cleanup:

```bash
kubectl delete -f k8s/test-scenarios/network-service-mismatch.yaml
```

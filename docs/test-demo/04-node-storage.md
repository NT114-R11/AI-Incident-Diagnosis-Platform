# Nhóm 04 – Lỗi Node & Storage

Các kịch bản kiểm tra sự cố ở tầng hạ tầng Node và PersistentVolumeClaim (Storage):

1. **Scenario 09** – Storage / PVC Pending (`PVC_PENDING` / `POD_PENDING`)
2. **Scenario 10** – Node Unschedulable (`POD_PENDING` + `NODE_UNSCHEDULABLE`)

---

## Scenario 09 – Storage / PVC Pending

**File:** `k8s/test-scenarios/storage-pvc-pending.yaml`  
**Alert:** `PVC_PENDING` / `POD_PENDING`  
**Detection:** Prometheus

### Mục tiêu
Mô phỏng PersistentVolumeClaim cấu hình sai `storageClassName` (`non-existent-sc`) khiến PVC và Pod gắn với nó bị kẹt ở trạng thái `Pending`.

### Thực hiện & Manual Monitoring

```bash
kubectl apply -f k8s/test-scenarios/storage-pvc-pending.yaml
kubectl get pvc,pods -n voting-app
kubectl describe pvc diagnosis-pending-pvc -n voting-app
kubectl describe pod diagnosis-storage-test -n voting-app
```

- Đối chiếu kết quả rule `PVC_PENDING`, `POD_PENDING` và gợi ý kiểm tra StorageClass/PVC từ AI trên Telegram.

### Manual Fix & Cleanup

```bash
kubectl delete -f k8s/test-scenarios/storage-pvc-pending.yaml
```

---

## Scenario 10 – Node Unschedulable

**Script:** `scripts/simulate-node-issue.sh`  
**Alert:** `POD_PENDING` (kèm thông tin Node `unschedulable` trong Kubernetes evidence)  
**Detection:** Prometheus + Kubernetes Collector

### Mục tiêu
Mô phỏng một worker node bị `cordon` (`Unschedulable`), khiến Pod mới cần schedule lên node đó bị kẹt `Pending` với event `FailedScheduling`.

### Thực hiện & Manual Monitoring

1. Chạy script mô phỏng:

```bash
./scripts/simulate-node-issue.sh
```

2. Manual monitoring:

```bash
kubectl get nodes
kubectl describe pod diagnosis-node-unschedulable-test -n voting-app
```

3. Kiểm tra chẩn đoán từ AI (`POD_PENDING` + `NODE_UNSCHEDULABLE`) và các bước kiểm tra node trên Telegram.

### Manual Fix & Cleanup

```bash
./scripts/simulate-node-issue.sh --recover
```

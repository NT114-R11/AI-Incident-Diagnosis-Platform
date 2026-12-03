# Nhóm 01 – Lỗi Pod & Container

Các kịch bản kiểm tra sự cố ở tầng Pod, Container và Application Logs:

1. **Scenario 01** – CrashLoopBackOff (`POD_CRASH_LOOP`)
2. **Scenario 02** – Application Error qua Loki (`APPLICATION_ERROR`)
3. **Scenario 07** – Container Image Pull Error (`IMAGE_PULL_BACKOFF`)
4. **Scenario 08** – Container Config Error (`CONTAINER_CONFIG_ERROR`)

---

## Scenario 01 – Kubernetes CrashLoopBackOff

**File:** `k8s/test-scenarios/crashloop-liveness.yaml`  
**Alert:** `POD_CRASH_LOOP`  
**Detection:** Prometheus

### Mục tiêu
Mô phỏng một ứng dụng bị lỗi liveness probe khiến Kubernetes liên tục restart container.

### Thực hiện & Manual Monitoring

```bash
kubectl apply -f k8s/test-scenarios/crashloop-liveness.yaml
kubectl get pods -n voting-app -w
kubectl get events -n voting-app --sort-by=.lastTimestamp
```

- Kiểm tra Prometheus alert `POD_CRASH_LOOP`, Alertmanager, và kết quả chẩn đoán trên Telegram.

### Manual Fix & Cleanup

```bash
kubectl delete -f k8s/test-scenarios/crashloop-liveness.yaml
```

---

## Scenario 02 – Application Error qua Loki

**File:** `k8s/test-scenarios/loki-error.yaml`  
**Alert:** `APPLICATION_ERROR`  
**Detection:** Loki Ruler

### Mục tiêu
Mô phỏng ứng dụng phát sinh lỗi ở tầng application mà không làm Pod chết.

### Thực hiện & Manual Monitoring

```bash
kubectl get pods -n monitoring -o wide
kubectl apply -f k8s/test-scenarios/loki-error.yaml
kubectl logs -n voting-app -l app=diagnosis-loki-test --all-containers=true
```

- Truy cập Grafana Explore (Loki) tìm log: `ERROR simulated application failure: database connection failed`.
- Kiểm tra Loki Ruler phát hiện `APPLICATION_ERROR`, Alertmanager và Telegram.

### Manual Fix & Cleanup

```bash
kubectl delete -f k8s/test-scenarios/loki-error.yaml
```

---

## Scenario 07 – Container Image Pull Error

**File:** `k8s/test-scenarios/container-image-pull.yaml`  
**Alert:** `IMAGE_PULL_BACKOFF`  
**Detection:** Prometheus

### Mục tiêu
Mô phỏng container cấu hình sai image tag dẫn đến trạng thái `ErrImagePull` / `ImagePullBackOff`.

### Thực hiện & Manual Monitoring

```bash
kubectl apply -f k8s/test-scenarios/container-image-pull.yaml
kubectl get pods -n voting-app -w
kubectl describe pod diagnosis-image-pull-test -n voting-app
```

- Đối chiếu kết quả rule `IMAGE_PULL_ERROR` và `investigation_steps` từ AI trên Telegram.

### Manual Fix & Cleanup

```bash
kubectl delete -f k8s/test-scenarios/container-image-pull.yaml
```

---

## Scenario 08 – Container Config Error

**File:** `k8s/test-scenarios/pod-missing-config.yaml`  
**Alert:** `CONTAINER_CONFIG_ERROR`  
**Detection:** Prometheus

### Mục tiêu
Mô phỏng container tham chiếu tới `ConfigMap` (`missing-app-config`) chưa tồn tại, gây lỗi `CreateContainerConfigError`.

### Thực hiện & Manual Monitoring

```bash
kubectl apply -f k8s/test-scenarios/pod-missing-config.yaml
kubectl get pods -n voting-app
kubectl describe pod diagnosis-config-error-test -n voting-app
```

- Đối chiếu kết quả rule `CONTAINER_CONFIG_ERROR` và gợi ý kiểm tra ConfigMap/Secret của AI trên Telegram.

### Manual Fix & Cleanup

Thử tự tay fix bằng cách tạo ConfigMap còn thiếu rồi kiểm tra Pod tự chuyển sang `Running` và alert chuyển `resolved`:

```bash
kubectl create configmap missing-app-config -n voting-app --from-literal=APP_ENV=local
kubectl get pod diagnosis-config-error-test -n voting-app -w
```

Cleanup:

```bash
kubectl delete -f k8s/test-scenarios/pod-missing-config.yaml
kubectl delete configmap missing-app-config -n voting-app --ignore-not-found
```

# Nhóm 02 – Tài nguyên (CPU/Memory) & Lưu lượng truy cập (Traffic Overload)

Các kịch bản kiểm tra quá tải tài nguyên và lưu lượng truy cập:

1. **Scenario 03** – High CPU (`HIGH_CPU`)
2. **Scenario 04** – Memory Pressure (`HIGH_MEMORY`)
3. **Scenario 05** – Access / Traffic Overload (`HIGH_TRAFFIC_LOAD` / `HIGH_CPU`)

---

## Scenario 03 – High CPU

**File:** `k8s/test-scenarios/prometheus-cpu.yaml`  
**Alert:** `HIGH_CPU`  
**Detection:** Prometheus  
**Ngưỡng:** CPU usage vượt 80% CPU limit trong 1 phút.

### Mục tiêu
Mô phỏng một container tiêu thụ CPU cao.

### Thực hiện & Manual Monitoring

```bash
kubectl apply -f k8s/test-scenarios/prometheus-cpu.yaml
kubectl top pods -n voting-app
```

- Kiểm tra alert `HIGH_CPU` trên Prometheus, Alertmanager và kết quả AI trên Telegram.

### Manual Fix & Cleanup

```bash
kubectl delete -f k8s/test-scenarios/prometheus-cpu.yaml
```

---

## Scenario 04 – Memory Pressure

**File:** `k8s/test-scenarios/prometheus-memory.yaml`  
**Alert:** `HIGH_MEMORY`  
**Detection:** Prometheus  
**Ngưỡng:** Memory usage vượt 512 MiB trong 1 phút.

### Mục tiêu
Kiểm tra khả năng thu thập, cảnh báo và chẩn đoán memory usage cao của container.

### Thực hiện & Manual Monitoring

```bash
kubectl apply -f k8s/test-scenarios/prometheus-memory.yaml
kubectl top pods -n voting-app
kubectl get pods -n voting-app
```

- Kiểm tra metrics memory trên Prometheus/Grafana, theo dõi có xảy ra `OOMKilled` hay không.
- Đối chiếu kết quả `HIGH_MEMORY` và gợi ý từ AI trên Telegram.

### Manual Fix & Cleanup

```bash
kubectl delete -f k8s/test-scenarios/prometheus-memory.yaml
```

---

## Scenario 05 – Access / Traffic Overload

**Files:** `k8s/test-scenarios/traffic-overload-target.yaml` + `scripts/simulate-traffic.sh`  
**Alert:** `HIGH_TRAFFIC_LOAD` / `HIGH_CPU`  
**Detection:** Prometheus

### Mục tiêu
Mô phỏng lưu lượng truy cập tăng đột biến vào Service gây quá tải CPU và tăng băng thông mạng vào Pod.

### Thực hiện & Manual Monitoring

1. Deploy target workload và service:

```bash
kubectl apply -f k8s/test-scenarios/traffic-overload-target.yaml
kubectl rollout status deploy/diagnosis-traffic-target -n voting-app
```

2. Bắt đầu bắn tải giả lập:

```bash
./scripts/simulate-traffic.sh diagnosis-traffic-target
```

3. Manual monitoring:

```bash
kubectl top pods -n voting-app
kubectl get pods -n voting-app
```

- Kiểm tra Prometheus alert (`HIGH_TRAFFIC_LOAD` / `HIGH_CPU`), Alertmanager và đối chiếu `investigation_steps` mà Gemini gửi về Telegram.

### Manual Fix & Cleanup

```bash
./scripts/simulate-traffic.sh --stop
kubectl delete -f k8s/test-scenarios/traffic-overload-target.yaml
```

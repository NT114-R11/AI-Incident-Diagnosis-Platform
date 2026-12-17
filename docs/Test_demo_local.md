# DACN – LOCAL DEMO & END-TO-END TEST RUNBOOK

**Project:** AI-Incident-Diagnosis-Platform  
**Environment:** Kind – Kubernetes Local  
**Namespace ứng dụng:** `voting-app`  
**Namespace monitoring:** `monitoring`

---

## 1. Mục tiêu demo

Chứng minh hệ thống có khả năng:
1. Giám sát Kubernetes (Pod, Container, Node, Service/Endpoints, PVC), Prometheus metrics, và Loki logs.
2. Phát hiện sự cố bằng Prometheus Rules và Loki Ruler → Alertmanager → AI Diagnosis API.
3. Thu thập evidence, chạy Rule-based + Gemini AI để gợi ý `probable_cause` và `investigation_steps`.
4. Lưu incident vào PostgreSQL và gửi cảnh báo tương tác qua Telegram.

**Nguyên tắc:** AI chỉ đưa ra chẩn đoán và khuyến nghị. Người quản trị thực hiện manual monitoring & manual fix để kiểm chứng độ hiệu quả của gợi ý từ AI.

---

## 2. Kiểm tra trước khi demo

### 2.1. Kiểm tra Kubernetes & Monitoring

```bash
kubectl get nodes
kubectl get pods -n voting-app
kubectl get pods -n monitoring
helm list -n monitoring
kubectl get svc -n monitoring
```

### 2.2. Port-forward (tùy chọn để xem UI)

```bash
# Terminal 1 – Grafana (http://localhost:3000)
kubectl port-forward -n monitoring svc/prometheus-stack-grafana 3000:80

# Terminal 2 – Prometheus (http://localhost:9090)
kubectl port-forward -n monitoring svc/prometheus-stack-kube-prometheus-prometheus 9090:9090

# Terminal 3 – Alertmanager (http://localhost:9093)
kubectl port-forward -n monitoring svc/prometheus-stack-kube-prometheus-alertmanager 9093:9093

# Terminal 4 – Loki (http://localhost:3100, khi cần debug)
kubectl port-forward -n monitoring svc/loki-gateway 3100:80
```

### 2.3. Cập nhật RBAC, PrometheusRule & Kiểm tra AI API / DB

```bash
kubectl apply -f k8s/base/ai-diagnosis/rbac.yaml
kubectl apply -f k8s/monitoring/prometheus-stack/prometheus-rules.yaml

kubectl logs deploy/ai-diagnosis-api -n voting-app
kubectl logs deploy/telegram-polling -n voting-app

kubectl exec deploy/db -n voting-app -- \
  psql -U postgres -d postgres -c "SELECT * FROM public.alembic_version;"
# Revision mong đợi: 11a51f2aa2a6
```

---

## 3. Danh sách các nhóm kịch bản test

Các kịch bản được tách theo từng nhóm trong thư mục `docs/test-demo/`:

| Nhóm | Nội dung | File hướng dẫn |
| :--- | :--- | :--- |
| **Nhóm 01** | Pod, Container & App Logs (`CrashLoopBackOff`, `Loki Error`, `ImagePullBackOff`, `CreateContainerConfigError`) | [01-pod-container.md](file:///home/tuana/Projects/Code/DACN/AI-Incident-Diagnosis-Platform/docs/test-demo/01-pod-container.md) |
| **Nhóm 02** | Tài nguyên & Lưu lượng (`High CPU`, `Memory Pressure`, `Access / Traffic Overload`) | [02-resource-traffic.md](file:///home/tuana/Projects/Code/DACN/AI-Incident-Diagnosis-Platform/docs/test-demo/02-resource-traffic.md) |
| **Nhóm 03** | Service & Replicas (`Deployment Replicas Mismatch`, `Service No Endpoints`) | [03-service-replicas.md](file:///home/tuana/Projects/Code/DACN/AI-Incident-Diagnosis-Platform/docs/test-demo/03-service-replicas.md) |
| **Nhóm 04** | Node & Storage (`PVC Pending`, `Node Unschedulable`) | [04-node-storage.md](file:///home/tuana/Projects/Code/DACN/AI-Incident-Diagnosis-Platform/docs/test-demo/04-node-storage.md) |

---

## 4. Kiểm tra Incident trong PostgreSQL & Alert Lifecycle

Sau mỗi kịch bản, kiểm tra DB:

```bash
kubectl exec deploy/db -n voting-app -- \
  psql -U postgres -d postgres -c \
  "SELECT id, fingerprint, alert_name, namespace, pod, severity, status, first_seen_at, last_seen_at, resolved_at
   FROM incident_management.incidents
   ORDER BY created_at DESC
   LIMIT 10;"
```

Xác nhận vòng đời: **Inactive → Firing (`created` / `updated` không trùng lặp) → Manual Fix → Resolved (`resolved_at` được cập nhật)**.

---

## 5. Checklist nghiệm thu & Nguyên tắc vận hành

| Hạng mục | Tiêu chí |
|---|---|
| Prometheus Rules | Phát hiện CrashLoop, High CPU/Memory, Image/Config Error, Pending, Replicas, PVC, Node, Traffic |
| Loki Ruler | Phát hiện Application Error |
| Alertmanager → AI API | Tiếp nhận webhook và không tạo duplicate incident |
| Evidence & Rules | Thu thập đủ Pod, Node, Service/Endpoints, PVC, Metrics, Logs |
| Gemini & Telegram | Sinh chẩn đoán & `investigation_steps` hữu ích cho manual monitoring |
| PostgreSQL & Lifecycle | Lưu incident và cập nhật `resolved_at` sau khi manual fix |

- Chỉ chạy **một kịch bản** tại một thời điểm, đợi hệ thống trở về bình thường trước khi chạy kịch bản tiếp theo.
- Luôn cleanup workload test sau khi kiểm chứng xong.

---

## 6. Bảng lệnh tạo lỗi trực tiếp trên app mục tiêu (`voting-app`)

Dùng khi demo thực tế trên `vote`, `result`, `worker`, `redis` (riêng Storage/PVC dùng file test riêng để tránh ảnh hưởng dữ liệu `db`):

| Nhóm lỗi | Lệnh tạo lỗi trực tiếp | Lệnh Manual Fix |
| :--- | :--- | :--- |
| **Access / Traffic Overload (`vote`)** | `./scripts/simulate-traffic.sh vote 8080` | `./scripts/simulate-traffic.sh --stop` |
| **Replicas quá tải (`vote`)** | `kubectl scale deploy vote -n voting-app --replicas=20` | `kubectl scale deploy vote -n voting-app --replicas=1` |
| **Dependency sập (`redis` down)** | `kubectl scale deploy redis -n voting-app --replicas=0` | `kubectl scale deploy redis -n voting-app --replicas=1` |
| **Container Image lỗi (`vote`)** | `kubectl set image deploy/vote vote=nginx:nonexistent-999 -n voting-app` | `kubectl rollout undo deploy/vote -n voting-app` |
| **Network / Service sai port (`result`)** | `kubectl patch svc result -n voting-app -p '{"spec":{"ports":[{"port":8081,"targetPort":9999}]}}'` | `kubectl patch svc result -n voting-app -p '{"spec":{"ports":[{"port":8081,"targetPort":80}]}}'` |
| **Node Unschedulable** | `./scripts/simulate-node-issue.sh` | `./scripts/simulate-node-issue.sh --recover` |
| **Storage / PVC Pending** | `kubectl apply -f k8s/test-scenarios/storage-pvc-pending.yaml` | `kubectl delete -f k8s/test-scenarios/storage-pvc-pending.yaml` |

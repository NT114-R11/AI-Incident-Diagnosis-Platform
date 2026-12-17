# Nhóm 03 – Lỗi Service, Replicas & Network (trên `voting-app`)

Các kịch bản kiểm tra lỗi ở tầng Deployment replicas, Service/Endpoints và kết nối mạng trực tiếp trên `example-voting-app`:

1. **Scenario 06** – Replicas quá tải / không đủ (`deployment/vote` scale 20)
2. **Scenario 11** – Network / Service Port Mismatch (`svc/result` sai `targetPort`)

*(Nếu cần chạy cô lập không ảnh hưởng `vote`/`result`, có thể dùng `k8s/test-scenarios/service-replicas-broken.yaml` và `k8s/test-scenarios/network-service-mismatch.yaml`).*

---

## Scenario 06 – Replicas không khả dụng (trực tiếp trên `vote`)

**Target:** `deployment/vote`  
**Alert:** `DEPLOYMENT_REPLICAS_MISMATCH` / `POD_PENDING`  
**Detection:** Prometheus

### Mục tiêu
Mô phỏng `deployment/vote` bị scale quá tài nguyên cụm (`20` replicas), dẫn đến nhiều Pod bị kẹt `Pending` (`ready_replicas < desired_replicas`).

### Thực hiện & Manual Monitoring

```bash
kubectl scale deploy vote -n voting-app --replicas=20
kubectl get deploy,pods -n voting-app -l app=vote
kubectl describe deploy vote -n voting-app
```

- Kiểm tra alert `DEPLOYMENT_REPLICAS_MISMATCH` / `POD_PENDING`, đối chiếu rule-based findings và gợi ý của Gemini trên Telegram.

### Manual Fix & Cleanup

```bash
kubectl scale deploy vote -n voting-app --replicas=1
```

---

## Scenario 11 – Network / Service Port Mismatch (trực tiếp trên `result`)

**Target:** `service/result`  
**Alert:** `APPLICATION_ERROR` (hoặc kiểm tra từ Ingress `502 Bad Gateway`)  
**Detection:** Kubernetes Collector + Loki Ruler

### Mục tiêu
Mô phỏng lỗi cấu hình mạng trên Service `result` của `example-voting-app`: `Pod result` vẫn `Running`, nhưng `svc/result` cấu hình sai `targetPort: 9999` (trong khi app nghe port `80`), khiến truy cập `http://result.voting.local:30080` bị lỗi kết nối.

### Thực hiện & Manual Monitoring

```bash
kubectl patch svc result -n voting-app -p '{"spec":{"ports":[{"port":8081,"targetPort":9999}]}}'
curl -I -H "Host: result.voting.local" http://localhost:30080 || true
kubectl describe svc result -n voting-app
```

*(Nếu cần tự động sinh log lỗi liên tục vào Loki để kích hoạt alert `APPLICATION_ERROR` ngay lập tức, chạy thêm file cô lập `kubectl apply -f k8s/test-scenarios/network-service-mismatch.yaml`).*

### Manual Fix & Cleanup

Khôi phục `targetPort` của `svc/result` về `80`:

```bash
kubectl patch svc result -n voting-app -p '{"spec":{"ports":[{"port":8081,"targetPort":80}]}}'
```

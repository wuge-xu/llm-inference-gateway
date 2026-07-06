# LLM Inference Gateway with Redis Cache

这是一个面向大模型推理场景的缓存网关服务项目。

## 项目简介

本项目基于 FastAPI、Redis、Prometheus、Grafana 和 Docker Compose 实现，用来模拟真实 LLM 推理服务中的完整链路。

主要包含：

- API 服务
- Redis 缓存
- 缓存管理接口
- Prometheus 指标暴露
- Grafana 可视化监控
- Docker Compose 容器编排

当前版本使用 Mock LLM 模拟模型推理延迟，后续可以替换为 vLLM 或其他真实大模型推理服务。

## 技术栈

- FastAPI
- Redis
- Prometheus
- Grafana
- Docker Compose
- Python

## 核心接口

- GET /health：健康检查
- POST /chat：聊天推理接口
- GET /metrics：Prometheus 指标接口
- GET /cache/stats：查看缓存统计
- GET /cache/keys：查看缓存 key
- DELETE /cache/clear：清空缓存

## 启动项目

docker compose up -d --build

## 访问地址

- FastAPI: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

Grafana 默认账号密码：admin / admin

## 测试命令

健康检查：curl http://localhost:8000/health

查看缓存统计：curl http://localhost:8000/cache/stats

查看缓存 key：curl http://localhost:8000/cache/keys

清空缓存：curl -X DELETE http://localhost:8000/cache/clear

运行压测：python3 scripts/benchmark.py

## 实验结果

清空缓存后运行 benchmark.py，可以看到第一次请求为 cache miss，后续相同请求为 cache hit。

示例结果：

第 1 次请求：cache miss，服务端延迟约 1200ms
第 2 次请求：cache hit，服务端延迟约 0.33ms
第 3 次请求：cache hit，服务端延迟约 0.32ms
第 4 次请求：cache hit，服务端延迟约 0.38ms
第 5 次请求：cache hit，服务端延迟约 0.8ms

## Prometheus 指标

- chat_requests_total
- chat_cache_hits_total
- chat_cache_misses_total
- chat_redis_errors_total
- chat_request_latency_seconds

## 项目亮点

- 实现了完整 API 服务链路
- 接入 Redis 作为 Response Cache
- 支持缓存 TTL、缓存查看和缓存清理
- 暴露 Prometheus 监控指标
- 使用 Grafana 构建可视化监控面板
- 使用 Docker Compose 编排 app、redis、prometheus、grafana 四个服务
- 后续可扩展接入 vLLM，与 LLM KV Cache 毕业论文方向结合

## Kubernetes / K3s 部署

除了 Docker Compose 版本，本项目也提供 Kubernetes 部署配置，可以将 FastAPI 网关服务和 Redis 缓存服务部署到 K3s 集群中。

Kubernetes 版本包含以下资源：

- Namespace: llm-gateway
- Redis Deployment
- Redis Service
- App Deployment
- App NodePort Service

### 部署命令

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/redis.yaml
kubectl apply -f k8s/app.yaml
```

查看资源状态：

```bash
kubectl get all -n llm-gateway
kubectl get pods -n llm-gateway -o wide
kubectl get svc -n llm-gateway
```

### 本地访问 K8s 服务

使用 port-forward 将 Kubernetes Service 转发到本地端口：

```bash
kubectl port-forward -n llm-gateway service/llm-gateway-app 18000:8000
```

然后在另一个终端访问：

```bash
curl http://localhost:18000/health
```

正常返回：

```json
{"app":"ok","redis":"ok"}
```

### 测试 K8s 版缓存链路

第一次请求：

```bash
curl -X POST "http://localhost:18000/chat" \
  -H "Content-Type: application/json" \
  -d '{"prompt":"请解释一下 Kubernetes 中 Pod 和 Service 的关系","system_prompt":"你是一个云原生面试辅导助手","model":"mock-llm"}'
```

第一次请求会触发 cache miss，服务调用 Mock LLM 并写入 Redis。

再次发送相同请求，会触发 cache hit，服务直接从 Redis 返回缓存结果。

### Kubernetes 版链路

```text
User Request
  -> localhost:18000
  -> kubectl port-forward
  -> Service: llm-gateway-app
  -> Pod: llm-gateway-app
  -> Service: redis
  -> Pod: redis
```

在 Kubernetes 中，App 通过 REDIS_HOST=redis 访问 Redis Service。Kubernetes 内部 DNS 会将 redis 解析为 Redis Service 地址，从而实现服务发现。

### 删除 Kubernetes 资源

```bash
kubectl delete -f k8s/app.yaml
kubectl delete -f k8s/redis.yaml
kubectl delete -f k8s/namespace.yaml
```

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

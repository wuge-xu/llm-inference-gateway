import hashlib
import json
import os
import time
from typing import Optional

import redis
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from pydantic import BaseModel, Field


REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
CACHE_TTL = int(os.getenv("CACHE_TTL", "3600"))

redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    db=REDIS_DB,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)

app = FastAPI(
    title="LLM Inference Gateway with Redis Cache",
    description="A simple LLM inference gateway with Redis response cache and Prometheus metrics.",
    version="0.2.0",
)


CHAT_REQUESTS_TOTAL = Counter(
    "chat_requests_total",
    "Total number of /chat requests."
)

CHAT_CACHE_HITS_TOTAL = Counter(
    "chat_cache_hits_total",
    "Total number of Redis cache hits."
)

CHAT_CACHE_MISSES_TOTAL = Counter(
    "chat_cache_misses_total",
    "Total number of Redis cache misses."
)

CHAT_REDIS_ERRORS_TOTAL = Counter(
    "chat_redis_errors_total",
    "Total number of Redis errors."
)

CHAT_REQUEST_LATENCY_SECONDS = Histogram(
    "chat_request_latency_seconds",
    "Latency of /chat requests.",
    ["cache_status"],
)


class ChatRequest(BaseModel):
    prompt: str = Field(..., min_length=1, description="User prompt")
    system_prompt: Optional[str] = Field(default="", description="System prompt")
    model: Optional[str] = Field(default="mock-llm", description="Model name")


class ChatResponse(BaseModel):
    answer: str
    cached: bool
    cache_status: str
    model: str
    latency_ms: float


def build_cache_key(request: ChatRequest) -> str:
    raw_text = f"{request.model}|{request.system_prompt}|{request.prompt}"
    prompt_hash = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()
    return f"llm:response:{prompt_hash}"


def call_mock_llm(request: ChatRequest) -> str:
    """
    第一版先用 Mock LLM 模拟真实模型推理。
    这里故意 sleep 1.2 秒，方便观察 Redis 缓存命中后的速度提升。
    后面接 vLLM 时，只需要替换这个函数。
    """
    time.sleep(1.2)

    return (
        "这是 Mock LLM 生成的回答。\n"
        f"你的问题是：{request.prompt}\n"
        "当前项目重点是打通 API、Redis、Prometheus、Grafana 和 Docker Compose 完整服务链路。"
    )


@app.get("/")
def root():
    return {
        "service": "LLM Inference Gateway",
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "metrics": "/metrics",
        "cache_stats": "/cache/stats",
        "cache_keys": "/cache/keys",
    }


@app.get("/health")
def health():
    try:
        redis_client.ping()
        redis_status = "ok"
    except Exception:
        redis_status = "error"

    return {
        "app": "ok",
        "redis": redis_status,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    CHAT_REQUESTS_TOTAL.inc()

    start_time = time.perf_counter()
    cache_key = build_cache_key(request)

    try:
        cached_value = redis_client.get(cache_key)

        if cached_value:
            CHAT_CACHE_HITS_TOTAL.inc()

            cached_data = json.loads(cached_value)
            latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

            CHAT_REQUEST_LATENCY_SECONDS.labels(cache_status="hit").observe(
                time.perf_counter() - start_time
            )

            return ChatResponse(
                answer=cached_data["answer"],
                cached=True,
                cache_status="hit",
                model=request.model or "mock-llm",
                latency_ms=latency_ms,
            )

        CHAT_CACHE_MISSES_TOTAL.inc()

        answer = call_mock_llm(request)

        redis_client.setex(
            cache_key,
            CACHE_TTL,
            json.dumps(
                {
                    "answer": answer,
                    "model": request.model,
                    "prompt": request.prompt,
                    "system_prompt": request.system_prompt,
                    "created_at": time.time(),
                },
                ensure_ascii=False,
            ),
        )

        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        CHAT_REQUEST_LATENCY_SECONDS.labels(cache_status="miss").observe(
            time.perf_counter() - start_time
        )

        return ChatResponse(
            answer=answer,
            cached=False,
            cache_status="miss",
            model=request.model or "mock-llm",
            latency_ms=latency_ms,
        )

    except redis.RedisError:
        CHAT_REDIS_ERRORS_TOTAL.inc()

        answer = call_mock_llm(request)
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

        CHAT_REQUEST_LATENCY_SECONDS.labels(cache_status="redis_error").observe(
            time.perf_counter() - start_time
        )

        return ChatResponse(
            answer=answer,
            cached=False,
            cache_status="redis_error",
            model=request.model or "mock-llm",
            latency_ms=latency_ms,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/cache/stats")
def cache_stats():
    try:
        keys = redis_client.keys("llm:response:*")

        ttl_values = []
        for key in keys:
            ttl_values.append(redis_client.ttl(key))

        valid_ttls = [ttl for ttl in ttl_values if ttl >= 0]

        return {
            "cache_key_pattern": "llm:response:*",
            "cache_key_count": len(keys),
            "cache_ttl_seconds": CACHE_TTL,
            "min_ttl_seconds": min(valid_ttls) if valid_ttls else None,
            "max_ttl_seconds": max(valid_ttls) if valid_ttls else None,
            "redis_db": REDIS_DB,
            "redis_status": "ok",
        }

    except redis.RedisError as e:
        raise HTTPException(status_code=500, detail=f"Redis error: {str(e)}")


@app.get("/cache/keys")
def cache_keys():
    try:
        keys = redis_client.keys("llm:response:*")

        result = []
        for key in keys:
            result.append(
                {
                    "key": key,
                    "ttl_seconds": redis_client.ttl(key),
                }
            )

        return {
            "count": len(result),
            "keys": result,
        }

    except redis.RedisError as e:
        raise HTTPException(status_code=500, detail=f"Redis error: {str(e)}")


@app.delete("/cache/clear")
def cache_clear():
    try:
        keys = redis_client.keys("llm:response:*")

        deleted_count = 0
        if keys:
            deleted_count = redis_client.delete(*keys)

        return {
            "message": "cache cleared",
            "deleted_count": deleted_count,
        }

    except redis.RedisError as e:
        raise HTTPException(status_code=500, detail=f"Redis error: {str(e)}")


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

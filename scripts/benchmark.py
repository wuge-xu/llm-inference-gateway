import time
import requests


URL = "http://localhost:8000/chat"

payload = {
    "prompt": "请解释一下 Kubernetes 中 Pod 和 Service 的关系",
    "system_prompt": "你是一个云原生面试辅导助手",
    "model": "mock-llm"
}


def send_request(index: int):
    start = time.perf_counter()

    response = requests.post(URL, json=payload, timeout=10)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)

    data = response.json()

    print(f"第 {index} 次请求")
    print(f"HTTP 状态码: {response.status_code}")
    print(f"是否命中缓存: {data.get('cached')}")
    print(f"缓存状态: {data.get('cache_status')}")
    print(f"服务端延迟: {data.get('latency_ms')} ms")
    print(f"客户端总耗时: {elapsed_ms} ms")
    print("-" * 50)


if __name__ == "__main__":
    for i in range(1, 6):
        send_request(i)
        time.sleep(0.5)

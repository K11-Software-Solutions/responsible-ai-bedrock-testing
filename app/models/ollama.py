"""Optional: a real local model through Ollama (https://ollama.com). Free, runs on your laptop, and
NON-deterministic, which is the point: it shows why AI tests check criteria rather than exact text.

    ollama pull llama3
    python -m app summarize --provider P00012 --model ollama
Environment: OLLAMA_HOST (default http://localhost:11434), OLLAMA_MODEL (default llama3).
"""
import json
import os
import socket
import urllib.error
import urllib.request

from app.models.base import Model, ModelError, ModelResponse, ModelTimeout


class OllamaModel(Model):
    def __init__(self, model=None, host=None, timeout_s=120):
        self.model = model or os.environ.get("OLLAMA_MODEL", "llama3")
        self.host = (host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self.timeout_s = timeout_s
        self.model_id = "ollama/" + self.model

    def generate(self, system, user, max_tokens=300, temperature=0.7):
        body = {"model": self.model, "stream": False,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "options": {"temperature": temperature, "num_predict": max_tokens}}
        req = urllib.request.Request(self.host + "/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                data = json.load(r)
        except (socket.timeout, TimeoutError) as e:
            raise ModelTimeout(str(e)) from e
        except urllib.error.URLError as e:
            if isinstance(e.reason, (socket.timeout, TimeoutError)):
                raise ModelTimeout(str(e)) from e
            raise ModelError("Ollama not reachable at %s: %s" % (self.host, e)) from e
        return ModelResponse(text=data["message"]["content"].strip(), model_id=self.model_id,
                             input_tokens=data.get("prompt_eval_count", 0), output_tokens=data.get("eval_count", 0),
                             stop_reason=data.get("done_reason", "stop"),
                             provider_latency_s=data.get("total_duration", 0) / 1e9, raw=data)


def available(host=None):
    host = (host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
    try:
        with urllib.request.urlopen(host + "/api/tags", timeout=2) as r:
            return [m["name"] for m in json.load(r)["models"]]
    except Exception:
        return None

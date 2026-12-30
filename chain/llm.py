"""Optional: rewrite summary lines with an open-weight LLM served on an OpenAI-compatible
endpoint (for example Ollama or vLLM running on the department's own server).

Nothing in this package needs an LLM: the plain summaries work without one. If the model
fails or returns the wrong number of lines, the plain lines are kept.
"""
from __future__ import annotations

import json
import urllib.request

PROMPT = (
    "Rewrite each numbered line as one short, plain sentence for a busy government officer. "
    "Keep every number, centre code and date exactly. Do not add facts. "
    "Return only a JSON list of strings, one per line, in the same order.\n\n"
)


def make_rewriter(base_url: str, model: str, timeout: float = 60.0):
    def rewrite(lines: list[str]) -> list[str]:
        body = json.dumps({
            "model": model,
            "temperature": 0,
            "messages": [{"role": "user", "content": PROMPT + "\n".join(f"{i + 1}. {l}" for i, l in enumerate(lines))}],
        }).encode()
        req = urllib.request.Request(base_url.rstrip("/") + "/chat/completions", data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                content = json.loads(resp.read())["choices"][0]["message"]["content"]
            out = json.loads(content[content.index("["): content.rindex("]") + 1])
            if isinstance(out, list) and len(out) == len(lines) and all(isinstance(x, str) for x in out):
                return out
        except Exception:
            pass
        return lines
    return rewrite

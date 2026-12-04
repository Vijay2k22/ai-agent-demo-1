#!/usr/bin/env bash
set -euo pipefail
rpm -q docker >/dev/null || dnf install -y docker
systemctl enable --now docker
if docker container inspect ollama >/dev/null 2>&1; then
  docker start ollama
else
  docker run -d --name ollama --restart unless-stopped \
    -e OLLAMA_NO_CLOUD=1 -v ollama:/root/.ollama ollama/ollama
fi
for attempt in {1..30}; do
  if docker exec ollama ollama list >/dev/null 2>&1; then
    docker exec ollama ollama show qwen2.5:1.5b >/dev/null 2>&1 ||
      docker exec ollama ollama pull qwen2.5:1.5b
    docker exec ollama ollama list
    exit 0
  fi
  sleep 2
done
docker logs --tail 15 ollama >&2
exit 1

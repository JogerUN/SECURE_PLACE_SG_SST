#!/usr/bin/env bash
# Isolated PostgreSQL on tmpfs. Run from any directory with Docker available.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose config --quiet
image=secure-place-mvp-verify:local
docker build -q -t "$image" api
pg=$(docker run -d --rm --network none --tmpfs /var/lib/postgresql/data \
    -e POSTGRES_DB=verify -e POSTGRES_HOST_AUTH_METHOD=trust postgres:16-alpine)
llm=''
cleanup() {
    if [[ -n "$llm" ]]; then docker stop "$llm" >/dev/null; fi
    docker stop "$pg" >/dev/null
}
trap cleanup EXIT
for ((i=0; i<60; i++)); do
    if docker exec "$pg" pg_isready -h 127.0.0.1 -U postgres -d verify >/dev/null; then break; fi
    sleep 1
done
docker exec "$pg" pg_isready -h 127.0.0.1 -U postgres -d verify
args=(--rm --network "container:$pg" -e TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1/verify)
if [[ -n "${LOCAL_LLM_GGUF:-}" ]]; then
    : "${LLAMA_SERVER_IMAGE:?Indique la imagen local de llama-server}"
    [[ -f "$LOCAL_LLM_GGUF" ]]
    llm=$(docker run --rm -d --network "container:$pg" --mount "type=bind,src=$LOCAL_LLM_GGUF,dst=/model.gguf,readonly" \
        "$LLAMA_SERVER_IMAGE" -m /model.gguf --host 127.0.0.1 --port 8080 --ctx-size 8192 --alias mistral-7b-instruct)
    docker run --rm --network "container:$pg" "$image" python -c '
import time
from urllib.request import urlopen
for _ in range(180):
    try:
        with urlopen("http://127.0.0.1:8080/health", timeout=2):
            break
    except OSError:
        time.sleep(1)
else:
    raise SystemExit("El LLM local no estuvo disponible")
'
    args+=(-e TEST_LOCAL_LLM=1)
fi
if [[ -n "${LOCAL_WHISPER_MODEL:-}" || -n "${TEST_STT_AUDIO:-}" ]]; then
    [[ -n "$llm" && -d "${LOCAL_WHISPER_MODEL:-}" && -f "${TEST_STT_AUDIO:-}" ]] || {
        echo 'El flujo completo requiere los dos modelos locales y una muestra de voz.' >&2
        exit 2
    }
    args+=(--mount "type=bind,src=$LOCAL_WHISPER_MODEL,dst=/model-stt,readonly"
           --mount "type=bind,src=$TEST_STT_AUDIO,dst=/sample.wav,readonly"
           -e WHISPER_MODEL_SIZE=/model-stt -e TEST_STT_AUDIO=/sample.wav)
fi
docker run "${args[@]}" "$image" python -m pytest -q -p no:cacheprovider "$@"

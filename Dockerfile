FROM ghcr.io/home-assistant/amd64-base-python:3.12-alpine3.19
#FROM ghcr.io/home-assistant/amd64-base:3.19

WORKDIR /usr/src/app

# Install system dependencies
RUN \
    apk add --no-cache \
    python3 \
    py3-pip \
    gcc \
    musl-dev \
    linux-headers \
    curl

COPY requirements.txt .
COPY run.sh /usr/src/app/
COPY rako_mqtt_bridge /usr/src/app/rako_mqtt_bridge/

RUN \
    python3 -m venv /usr/src/app && \
    . /usr/src/app/bin/activate && \
    pip install --no-cache-dir -r /usr/src/app/requirements.txt

RUN mkdir -p /data

# Set healthcheck
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:9761 || exit 1

ENTRYPOINT ["/usr/src/app/run.sh"]

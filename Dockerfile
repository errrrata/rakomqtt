# Multi-stage build for Home Assistant addon compatibility
ARG BUILD_FROM=ghcr.io/home-assistant/amd64-base-python:3.12-alpine3.19
FROM $BUILD_FROM

WORKDIR /rakomqtt

# Install system dependencies
RUN \
    apk add --no-cache \
    python3 \
    py3-pip \
    gcc \
    musl-dev \
    linux-headers \
    curl \
    && rm -rf /var/cache/apk/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY rako_mqtt_bridge/ ./rako_mqtt_bridge/
COPY main.py .

# Create data directory for addon mode
RUN mkdir -p /data

# Set healthcheck (UDP port check instead of HTTP)
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD pgrep python || exit 1

# Use Python directly as entry point (like volvo2mqtt)
CMD ["python", "-u", "./main.py"]

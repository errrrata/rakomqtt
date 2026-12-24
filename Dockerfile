FROM python:3.12-slim AS base
WORKDIR /rakomqtt
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Tests: docker build --target test -t rakomqtt:test .
FROM base AS test
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

FROM base
COPY src/ .
HEALTHCHECK --interval=60s --timeout=5s --start-period=60s \
  CMD ["python", "-c", "import os, sys, time; sys.exit(time.time() - os.stat('/tmp/rakomqtt-alive').st_mtime > 150)"]
CMD [ "python", "-u", "main.py" ]

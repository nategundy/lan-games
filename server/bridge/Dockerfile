FROM python:3.12-slim

# build-essential is here because zeroc-ice may compile from source.
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY bridge.py .

# Provide a Murmur.ice slice matching your Mumble version (mounted via compose)
# and point MURMUR_SLICE at it. The MUMBLE_ICE_SECRET must match mumble-server.ini.
ENV BRIDGE_HOST=0.0.0.0 \
    BRIDGE_PORT=7799 \
    MUMBLE_ICE_HOST=127.0.0.1 \
    MUMBLE_ICE_PORT=6502 \
    MUMBLE_SERVER_ID=1 \
    REASSERT_SECONDS=4

CMD ["python", "bridge.py"]

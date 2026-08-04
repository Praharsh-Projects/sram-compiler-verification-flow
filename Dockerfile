FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        iverilog \
        python3 \
        python3-pip \
        python3-venv \
        yosys \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY . .
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir -e '.[dev]'

ENV PATH="/opt/venv/bin:${PATH}"
CMD ["make", "verify"]

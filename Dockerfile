FROM python:3.14-slim

WORKDIR /usr/local/app

COPY requirements.txt ./

RUN apt-get update \
 && apt-get install -y \
    bash \
    curl \
    iproute2 \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir -r requirements.txt
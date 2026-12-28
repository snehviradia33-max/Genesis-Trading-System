FROM gcc:14
RUN apt-get update && apt-get install -y --no-install-recommends cmake && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN cmake -S starters/cpp -B build && cmake --build build --config Release

FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir pandas numpy
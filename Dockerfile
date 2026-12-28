FROM python:3.11-slim AS cpp-builder

RUN apt-get update \
 && apt-get install -y --no-install-recommends g++ \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backtester/lab/run.cpp backtester/lab/run.cpp
COPY exchange/book_lab/book.cpp exchange/book_lab/book.cpp

RUN mkdir -p /app/bin \
 && g++ -O3 -std=c++17 -static-libstdc++ -static-libgcc backtester/lab/run.cpp -o /app/bin/backtester \
 && g++ -O3 -std=c++17 -static-libstdc++ -static-libgcc exchange/book_lab/book.cpp -o /app/bin/book

FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY --from=cpp-builder /app/bin /app/bin
COPY . .

RUN pip install --no-cache-dir pandas numpy pyarrow
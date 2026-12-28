FROM gcc:14 AS cpp-builder
WORKDIR /app
COPY . .
RUN mkdir -p /app/bin \
 && g++ -O3 -std=c++17 backtester/lab/run.cpp -o /app/bin/backtester \
 && g++ -O3 -std=c++17 exchange/book_lab/book.cpp -o /app/bin/book

FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=cpp-builder /app/bin /app/bin
COPY . .
RUN pip install --no-cache-dir pandas numpy pyarrow

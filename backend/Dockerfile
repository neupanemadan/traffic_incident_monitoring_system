# ---- Build stage ----
# Use slim image — no dev tools, smaller surface area
FROM python:3.13-slim AS builder

WORKDIR /app

# Install dependencies into a separate prefix so we can copy them cleanly
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ---- Runtime stage ----
FROM python:3.13-slim AS runtime

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application source
COPY app/ ./app/

# Create the data directory for the SQLite file
RUN mkdir -p /app/data

# Don't run as root inside the container
RUN adduser --disabled-password --gecos "" appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# uvicorn binds to 0.0.0.0 so Docker can forward traffic to it
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

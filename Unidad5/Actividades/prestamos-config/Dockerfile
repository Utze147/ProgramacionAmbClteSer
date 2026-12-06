ARG PYTHON_BASE=python:3.12.12-slim-bookworm
FROM ${PYTHON_BASE} AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 appuser
USER appuser
EXPOSE 8000

FROM base AS inventory
COPY inventory.py .
CMD ["uvicorn", "inventory:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS loans
COPY loans.py .
CMD ["uvicorn", "loans:app", "--host", "0.0.0.0", "--port", "8000"]

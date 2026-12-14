FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=10000

WORKDIR /app

COPY requirements.txt ./

RUN python --version && \
    pip --version && \
    pip install --no-cache-dir --upgrade pip setuptools wheel

<<<<<<< HEAD:backend/Dockerfile
RUN pip install --no-cache-dir \
    torch==2.2.2 \
    --index-url https://download.pytorch.org/whl/cpu

=======
>>>>>>> e664fbfae6fe983308d002087ee72b400655e3fa:Dockerfile
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 10000

<<<<<<< HEAD:backend/Dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:10000", "app:app"]
=======
CMD ["gunicorn", "--bind", "0.0.0.0:10000", "--workers", "1", "--threads", "2", "--timeout", "300", "app:app"]
>>>>>>> e664fbfae6fe983308d002087ee72b400655e3fa:Dockerfile

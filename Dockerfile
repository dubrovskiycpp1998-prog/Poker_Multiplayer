FROM python:3.12-slim

LABEL maintainer="dubrovskiycpp1998@gmail.com"
LABEL version="1.0"
LABEL description="FastAPI application of the multiplayer poker"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

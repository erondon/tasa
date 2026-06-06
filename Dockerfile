FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY monitor_binance.py .

CMD ["python", "-u", "monitor_binance.py"]

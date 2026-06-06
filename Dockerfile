FROM python:3.13-slim

WORKDIR /app

RUN pip install requests python-dotenv

COPY monitor_binance.py .

CMD ["python", "-u", "monitor_binance.py"]

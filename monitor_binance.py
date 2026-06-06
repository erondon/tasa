import os
import requests
import csv
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

VEN_TZ = ZoneInfo("America/Caracas")

API_URL = os.environ["API_URL"]
API_KEY = os.environ["API_KEY"]
CSV_FILE = Path(__file__).parent / "data" / "binance_highs.csv"
INTERVAL_HOURS = int(os.getenv("INTERVAL_HOURS", "3"))

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
TELEGRAM_PERSONAL_CHAT_ID = os.environ["TELEGRAM_PERSONAL_CHAT_ID"]
TELEGRAM_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"


def get_binance_ask() -> float:
    headers = {"Authorization": f"Bearer {API_KEY}"}
    response = requests.get(API_URL, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()
    for rate in data["rates"]:
        if rate["market"] == "binance":
            return float(rate["ask"])
    raise ValueError("Mercado 'binance' no encontrado en la respuesta")


CSV_FILE.parent.mkdir(parents=True, exist_ok=True)


def send_telegram(message: str, chat_id: str = TELEGRAM_CHAT_ID):
    try:
        requests.post(TELEGRAM_URL, json={"chat_id": chat_id, "text": message}, timeout=10)
    except Exception as e:
        print(f"Error al enviar mensaje Telegram: {e}")


def load_max_from_csv() -> float | None:
    if not CSV_FILE.exists() or CSV_FILE.stat().st_size == 0:
        return None
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        values = [float(row["binance_ask"]) for row in reader]
    return max(values) if values else None


def append_csv(timestamp: datetime, ask: float):
    write_header = not CSV_FILE.exists() or CSV_FILE.stat().st_size == 0
    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(["fecha_hora", "binance_ask"])
        writer.writerow([timestamp.strftime("%Y-%m-%d %H:%M:%S"), ask])


def main():
    saved_max = load_max_from_csv()

    print("Obteniendo tasa actual de Binance...")
    now = datetime.now(VEN_TZ)
    ask = get_binance_ask()

    if saved_max is None:
        threshold = ask
        append_csv(now, ask)
        print(f"[{now:%Y-%m-%d %H:%M:%S}] Tasa inicial (ask): {ask} Bs/USD — guardada en CSV")
    elif ask > saved_max:
        threshold = ask
        append_csv(now, ask)
        msg = f"🔺 NUEVO MÁXIMO BINANCE\n{now:%Y-%m-%d %H:%M:%S} (VEN)\nTasa: {ask} Bs/USD\nAnterior: {saved_max} Bs/USD"
        send_telegram(msg)
        print(f"[{now:%Y-%m-%d %H:%M:%S}] NUEVO MAXIMO al iniciar: {ask} Bs/USD (anterior: {saved_max}) — guardado en CSV")
    else:
        threshold = saved_max
        append_csv(now, ask)
        msg = f"📊 Tasa Binance\n{now:%Y-%m-%d %H:%M:%S} (VEN)\nTasa: {ask} Bs/USD\nMáximo histórico: {threshold} Bs/USD"
        send_telegram(msg, TELEGRAM_PERSONAL_CHAT_ID)
        print(f"[{now:%Y-%m-%d %H:%M:%S}] Tasa al iniciar: {ask} Bs/USD (umbral: {threshold})")

    print(f"Monitoreando cada {INTERVAL_HOURS}h. Umbral actual: {threshold}\n")

    while True:
        time.sleep(INTERVAL_HOURS * 3600)

        now = datetime.now(VEN_TZ)
        try:
            ask = get_binance_ask()
        except Exception as e:
            print(f"[{now:%Y-%m-%d %H:%M:%S}] Error al obtener tasa: {e}")
            continue

        if ask > threshold:
            append_csv(now, ask)
            msg = f"🔺 NUEVO MÁXIMO BINANCE\n{now:%Y-%m-%d %H:%M:%S} (VEN)\nTasa: {ask} Bs/USD\nAnterior: {threshold} Bs/USD"
            send_telegram(msg)
            print(f"[{now:%Y-%m-%d %H:%M:%S}] NUEVO MAXIMO: {ask} Bs/USD (anterior: {threshold}) — guardado en CSV")
            threshold = ask
        else:
            append_csv(now, ask)
            msg = f"📊 Tasa Binance\n{now:%Y-%m-%d %H:%M:%S} (VEN)\nTasa: {ask} Bs/USD\nMáximo histórico: {threshold} Bs/USD"
            send_telegram(msg, TELEGRAM_PERSONAL_CHAT_ID)
            print(f"[{now:%Y-%m-%d %H:%M:%S}] Sin cambio relevante: {ask} Bs/USD (umbral: {threshold})")


if __name__ == "__main__":
    main()

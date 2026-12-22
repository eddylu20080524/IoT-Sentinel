
import csv
import math
from datetime import datetime
from pathlib import Path

# 感測器異常判斷門檻
TEMP_LIMIT = 30.0
HUMIDITY_LIMIT = 60.0

# CSV 儲存於 utils.py 所在資料夾
CSV_FILE = Path(__file__).resolve().parent / "sensor_history.csv"


def create_sensor_record(temperature, humidity):
    """建立並驗證一筆感測資料。"""
    temperature = float(temperature)
    humidity = float(humidity)

    if not math.isfinite(temperature) or not math.isfinite(humidity):
        raise ValueError("感測數值必須是有效數字")

    return {
        "temperature": temperature,
        "humidity": humidity
    }


def check_sensor_status(record):
    """依照溫度與濕度門檻判斷感測資料是否異常。"""
    alerts = []

    if record["temperature"] >= TEMP_LIMIT:
        alerts.append("溫度異常")

    if record["humidity"] >= HUMIDITY_LIMIT:
        alerts.append("濕度異常")

    return {
        "status": "異常" if alerts else "正常",
        "alerts": alerts
    }


def format_sensor_record(record, result):
    """將感測資料整理成容易閱讀的文字。"""
    message = (
        f"溫度：{record['temperature']:.1f} °C\n"
        f"濕度：{record['humidity']:.1f} %\n"
        f"狀態：{result['status']}"
    )

    if result["alerts"]:
        message += "\n異常項目：" + "、".join(result["alerts"])

    return message


def add_sensor_history(history, record, result):
    """將感測資料加入歷史紀錄清單。"""
    history.append({
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "temperature": record["temperature"],
        "humidity": record["humidity"],
        "status": result["status"],
        "alerts": "、".join(result["alerts"])
    })
    return history


def save_sensor_history(history):
    """將歷史紀錄以 CSV 格式附加儲存。"""
    try:
        file_exists = CSV_FILE.exists() and CSV_FILE.stat().st_size > 0

        with open(CSV_FILE, "a", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "time", "temperature", "humidity",
                    "status", "alerts"
                ]
            )

            if not file_exists:
                writer.writeheader()

            writer.writerows(history)

        return True

    except OSError as error:
        print(f"CSV 儲存失敗：{error}")
        return False


def load_sensor_history():
    """讀取已儲存的 CSV 歷史紀錄。"""
    try:
        if not CSV_FILE.exists():
            return []

        with open(CSV_FILE, "r", newline="", encoding="utf-8-sig") as file:
            return list(csv.DictReader(file))

    except (OSError, csv.Error) as error:
        print(f"CSV 讀取失敗：{error}")
        return []


def count_json_values(data):
    """遞迴計算 JSON 結構中的資料值數量。"""
    if isinstance(data, dict):
        return sum(count_json_values(value) for value in data.values())

    if isinstance(data, list):
        return sum(count_json_values(item) for item in data)

    # 遞迴終止條件：遇到一般資料值
    return 1
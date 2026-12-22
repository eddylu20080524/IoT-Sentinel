"""資料解析與 CSV 寫入。"""
import csv
import json
import os
from datetime import datetime


def parse_data(payload):
    """將 MQTT 內容轉成字典,格式錯誤回傳 None。"""
    try:
        data = json.loads(payload.decode("utf-8"))
        return {"temperature": float(data["temperature"]),
                "humidity": float(data["humidity"])}
    except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
        return None


def count_json_values(data):
    """遞迴計算巢狀 JSON 的資料值數量。"""
    if isinstance(data, dict):
        return sum(count_json_values(value) for value in data.values())
    if isinstance(data, list):
        return sum(count_json_values(item) for item in data)
    return 1  # 終止條件


def save_csv(path, data):
    """附加一筆含時間的資料到 CSV,成功回傳 True。"""
    row = {"time": datetime.now().isoformat(timespec="seconds"), **data}
    try:
        is_new = not os.path.exists(path) or os.path.getsize(path) == 0
        with open(path, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(row))
            if is_new:
                writer.writeheader()
            writer.writerow(row)
        return True
    except OSError as error:
        print("CSV 寫入失敗(檔案是否被 Excel 開啟?):", error)
        return False

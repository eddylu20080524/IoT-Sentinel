"""電腦端:監聽 ESP32 資料並寫入 CSV。"""
import os

import paho.mqtt.client as mqtt

import utils

MQTT_PASSWORD = "XXXXXXX"  # 請填寫(上傳 GitHub 前務必清空)
TOPIC = "D1546569/aita/esp32/fridge/status"
CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "history.csv")


def on_connect(client, userdata, flags, reason_code, properties):
    """連線成功後訂閱。"""
    print("MQTT 連線:", reason_code)
    if not reason_code.is_failure:
        client.subscribe(TOPIC)


def on_message(client, userdata, message):
    """顯示資料並寫入 CSV。"""
    data = utils.parse_data(message.payload)
    if data is None:
        print("收到無效資料")
        return
    print(f"溫度 {data['temperature']:.1f} °C  濕度 {data['humidity']:.1f} %  "
          f"資料值 {utils.count_json_values(data)} 個")
    utils.save_csv(CSV_PATH, data)


def listen():
    """連線並持續監聽,按 Ctrl+C 結束。"""
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="iot_sentinel_pc")
    client.username_pw_set("aita", MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.connect("mqtt.clearsky.idv.tw", 1883)
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n停止監聽")
    except OSError as error:
        print("連線失敗:", error)
    finally:
        client.disconnect()


if __name__ == "__main__":
    while True:
        choice = input("\n1 開始監聽  0 離開\n> ").strip()
        if choice == "1":
            listen()
        elif choice == "0":
            break
        else:
            print("請輸入 1 或 0")


import json
import time
import paho.mqtt.client as mqtt

from utils import (
    create_sensor_record,
    check_sensor_status,
    format_sensor_record,
    add_sensor_history,
    save_sensor_history,
    load_sensor_history,
    count_json_values
)

BROKER = "192.168.137.191"
PORT = 1883

SENSOR_TOPIC = "home/iot/device01/sensor"
ALARM_TOPIC = "home/iot/device01/alarm"

OFFLINE_TIMEOUT = 30

sensor_history = []
last_message_time = None
device_online = None
alarm_state = None


def publish_alarm(client, should_alarm):
    """依照警報狀態變化，發布控制指令給 ESP32。"""
    global alarm_state

    if alarm_state == should_alarm:
        return

    command = "ALARM_ON" if should_alarm else "ALARM_OFF"

    try:
        result = client.publish(
            ALARM_TOPIC,
            payload=command,
            qos=1,
            retain=False
        )

        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            alarm_state = should_alarm
            print(f"已發布警報指令：{command}")
        else:
            print(f"警報指令發布失敗，代碼：{result.rc}")

    except (OSError, ValueError) as error:
        print(f"警報發布錯誤：{error}")


def on_connect(client, userdata, flags, reason_code, properties):
    """MQTT 連線成功後訂閱 ESP32 的感測資料。"""
    if reason_code == 0:
        print("MQTT Broker 連線成功！")
        client.subscribe(SENSOR_TOPIC, qos=1)
        print(f"已訂閱 Topic：{SENSOR_TOPIC}")
    else:
        print(f"MQTT 連線失敗，代碼：{reason_code}")


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    """偵測 MQTT 連線中斷。"""
    if reason_code != 0:
        print("MQTT 連線中斷，等待重新連線...")


def on_message(client, userdata, message):
    """接收感測資料、判斷異常、儲存紀錄並控制警報。"""
    global last_message_time
    global device_online

    try:
        data = json.loads(message.payload.decode("utf-8"))

        temperature = data["temperature"]
        humidity = data["humidity"]

        record = create_sensor_record(temperature, humidity)
        result = check_sensor_status(record)

        last_message_time = time.monotonic()
        device_online = True

        # 統計 JSON 結構中的資料值
        value_count = count_json_values(data)

        print("\n========== 感測資料 ==========")
        print(format_sensor_record(record, result))
        print(f"JSON 資料值數量：{value_count}")
        print("==============================")

        add_sensor_history(sensor_history, record, result)

        # 每收到一筆資料就立即儲存
        save_sensor_history([sensor_history[-1]])

        # 異常時開啟警報，正常時關閉警報
        publish_alarm(client, result["status"] == "異常")

    except (ValueError, KeyError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as error:
        print(f"感測資料格式錯誤：{error}")


def show_history():
    """顯示已儲存的感測資料。"""
    history = load_sensor_history()

    if not history:
        print("\n目前沒有歷史紀錄。")
        return

    print("\n========== 歷史紀錄 ==========")

    for item in history[-20:]:
        print(
            f"{item['time']} | "
            f"溫度：{item['temperature']} °C | "
            f"濕度：{item['humidity']} % | "
            f"狀態：{item['status']}"
        )

        if item["alerts"]:
            print(f"異常項目：{item['alerts']}")

    print("==============================")
    print(f"目前共 {len(history)} 筆紀錄。")


def monitor():
    """啟動 MQTT 監控並偵測設備離線。"""
    global last_message_time
    global device_online
    global alarm_state

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="iot_sentinel_pc"
    )

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    try:
        print("\n正在連接 MQTT Broker...")
        client.connect(BROKER, PORT, keepalive=60)

        last_message_time = time.monotonic()
        device_online = None
        alarm_state = None

        client.loop_start()

        print("監控已啟動，按 Ctrl+C 停止。")

        while True:
            time.sleep(1)

            if last_message_time is not None:
                elapsed = time.monotonic() - last_message_time

                if elapsed > OFFLINE_TIMEOUT and device_online is not False:
                    device_online = False

                    print("\n警告：超過 30 秒未收到感測資料！")
                    print("設備可能已離線或發生通訊異常。")

                    publish_alarm(client, True)

    except KeyboardInterrupt:
        print("\n使用者停止監控。")

    except (OSError, ValueError) as error:
        print(f"MQTT 監控錯誤：{error}")

    finally:
        if client.is_connected():
            publish_alarm(client, False)

        client.loop_stop()
        client.disconnect()

        print("MQTT 已中斷連線。")


def main():
    """提供使用者操作選單。"""
    while True:
        print("\n========== IoT Sentinel ==========")
        print("1. 啟動設備監控")
        print("2. 查看歷史紀錄")
        print("3. 離開系統")
        print("==================================")

        choice = input("請輸入選項（1-3）：").strip()

        if choice == "1":
            monitor()

        elif choice == "2":
            show_history()

        elif choice == "3":
            print("感謝使用 IoT Sentinel！")
            break

        else:
            print("輸入錯誤，請輸入 1、2 或 3。")


if __name__ == "__main__":
    main()
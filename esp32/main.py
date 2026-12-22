"""ESP32:讀取 DHT11、超過門檻就警報、用 MQTT 發布資料。"""
import time
import json
import network
import dht
from machine import Pin, PWM
from umqtt.simple import MQTTClient

# ===== 請填寫(上傳 GitHub 前務必清空)=====
WIFI_SSID = "XXXXXXX"
WIFI_PASSWORD = "XXXXXXX"
MQTT_PASSWORD = "XXXXXX"
# ========================================
TOPIC = b"D1546569/aita/esp32/fridge/status"
TEMP_LIMIT = 29
HUMIDITY_LIMIT = 60

sensor = dht.DHT11(Pin(4))
red_led = Pin(25, Pin.OUT, value=0)
green_led = Pin(26, Pin.OUT, value=0)
buzzer = PWM(Pin(18), freq=500, duty=0)  # 被動式蜂鳴器
wlan = network.WLAN(network.STA_IF)


def set_alarm(state):
    """控制紅燈、綠燈與蜂鳴器。"""
    red_led.value(1 if state else 0)
    green_led.value(0 if state else 1)
    buzzer.duty(512 if state else 0)


def read_sensor():
    """讀取溫濕度,失敗回傳 None。"""
    try:
        sensor.measure()
        return {"temperature": sensor.temperature(),
                "humidity": sensor.humidity()}
    except OSError as error:
        print("感測器讀取失敗:", error)
        return None


def connect():
    """連接 Wi-Fi 與 MQTT,回傳 client;失敗回傳 None。"""
    try:
        wlan.active(True)
        if not wlan.isconnected():
            wlan.connect(WIFI_SSID, WIFI_PASSWORD)
            for _ in range(20):
                if wlan.isconnected():
                    break
                time.sleep(0.5)
        if not wlan.isconnected():
            print("Wi-Fi 連線失敗")
            return None
        client = MQTTClient("D1546569", "mqtt.clearsky.idv.tw", port=1883,
                            user="aita", password=MQTT_PASSWORD, keepalive=60)
        client.connect()
        print("MQTT 已連線")
        return client
    except Exception as error:
        print("連線失敗:", error)
        return None


def run():
    """每 10 秒量測、判斷、發布;斷網時本機警報照常運作。"""
    client = None
    while True:
        data = read_sensor()
        if data:
            alarm = (data["temperature"] > TEMP_LIMIT
                     or data["humidity"] > HUMIDITY_LIMIT)
            set_alarm(alarm)
            print(data, "警報" if alarm else "正常")
        if client is None:
            client = connect()
        if client and data:
            try:
                client.publish(TOPIC, json.dumps(data))
            except Exception as error:
                print("發布失敗,下次重連:", error)
                client = None
        time.sleep(3)


if __name__ == "__main__":
    try:
        run()
    finally:
        set_alarm(False)  # 停止程式時關閉蜂鳴器
        green_led.value(0)
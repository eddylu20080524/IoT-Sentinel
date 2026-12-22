import network
import time
import machine
import dht
import ujson
from umqtt.simple import MQTTClient

# ===== 1. 基本設定 =====
from wifi_config import WIFI_SSID, WIFI_PASSWORD
MQTT_SERVER = "192.168.137.191"
MQTT_PORT = 1883
CLIENT_ID = "ESP32_IOT_SENTINEL"

TOPIC_SENSOR = b"home/iot/device01/sensor"
TOPIC_ALARM = b"home/iot/device01/alarm"

TEMP_LIMIT = 30
HUMIDITY_LIMIT = 60
SENSOR_INTERVAL = 10000
RECONNECT_INTERVAL = 3000
SENSOR_FAIL_LIMIT = 3

# ===== 2. 硬體初始化 =====
sensor = dht.DHT11(machine.Pin(4))
red_led = machine.Pin(25, machine.Pin.OUT)
green_led = machine.Pin(26, machine.Pin.OUT)
buzzer = machine.PWM(machine.Pin(18), freq=1000, duty_u16=0)

wlan = network.WLAN(network.STA_IF)
mqtt_client = None

red_led.value(0)
green_led.value(0)
buzzer.duty_u16(0)

# ===== 3. 狀態變數 =====
sensor_fail_count = 0
sensor_fault = False
env_alarm = False
remote_alarm = False
wifi_was_connected = False

last_sensor_time = time.ticks_ms()
last_wifi_attempt = 0
last_mqtt_attempt = 0

buzzer_mode = None
buzzer_start = time.ticks_ms()
buzzer_on = False

# ===== 4. 蜂鳴器控制 =====
def buzzer_off():
    buzzer.duty_u16(0)

def update_buzzer(now):
    global buzzer_mode, buzzer_start, buzzer_on

    if sensor_fault:
        mode = "fault"
        frequency = 500
    elif env_alarm or remote_alarm:
        mode = "alarm"
        frequency = 1000
    else:
        mode = None

    if mode != buzzer_mode:
        buzzer_mode = mode
        buzzer_start = now
        buzzer_on = False
        buzzer_off()

    if mode is None:
        return

    elapsed = time.ticks_diff(now, buzzer_start)
    should_be_on = elapsed % 1000 < 300

    if should_be_on != buzzer_on:
        buzzer_on = should_be_on
        if buzzer_on:
            buzzer.freq(frequency)
            buzzer.duty_u16(32768)
        else:
            buzzer_off()

# ===== 5. LED 控制 =====
def update_led():
    online = wlan.isconnected() and mqtt_client is not None

    if sensor_fault or env_alarm or remote_alarm:
        red_led.value(1)
        green_led.value(0)
    elif online:
        red_led.value(0)
        green_led.value(1)
    else:
        red_led.value(0)
        green_led.value(0)

# ===== 6. MQTT 接收指令 =====
def mqtt_callback(topic, msg):
    global remote_alarm

    if topic == TOPIC_ALARM:
        if msg == b"ALARM_ON":
            remote_alarm = True
            print("收到 Python 警報指令")
        elif msg == b"ALARM_OFF":
            remote_alarm = False
            print("收到 Python 解除警報指令")

# ===== 7. Wi-Fi 連線 =====
def connect_wifi():
    global last_wifi_attempt

    if wlan.isconnected():
        return

    now = time.ticks_ms()
    if time.ticks_diff(now, last_wifi_attempt) < RECONNECT_INTERVAL:
        return

    last_wifi_attempt = now

    try:
        if not wlan.active():
            wlan.active(True)

        print("正在連接 Wi-Fi...")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)

    except Exception as e:
        print("Wi-Fi 連線錯誤:", e)

# ===== 8. MQTT 連線 =====
def disconnect_mqtt():
    global mqtt_client

    if mqtt_client is not None:
        try:
            mqtt_client.disconnect()
        except Exception:
            pass

    mqtt_client = None

def connect_mqtt():
    global mqtt_client, last_mqtt_attempt, remote_alarm

    if not wlan.isconnected() or mqtt_client is not None:
        return

    now = time.ticks_ms()
    if time.ticks_diff(now, last_mqtt_attempt) < RECONNECT_INTERVAL:
        return

    last_mqtt_attempt = now

    try:
        print("正在連接 MQTT...")
        client = MQTTClient(
            CLIENT_ID,
            MQTT_SERVER,
            port=MQTT_PORT,
            keepalive=30
        )
        client.set_callback(mqtt_callback)
        client.connect()
        client.subscribe(TOPIC_ALARM, qos=1)

        mqtt_client = client
        remote_alarm = False

        print("MQTT 連線成功！")

    except Exception as e:
        print("MQTT 連線失敗:", e)
        disconnect_mqtt()

# ===== 9. 感測器讀取 =====
def read_sensor():
    global sensor_fail_count, sensor_fault, env_alarm

    try:
        sensor.measure()
        temperature = sensor.temperature()
        humidity = sensor.humidity()

        if not (-40 <= temperature <= 80 and 0 <= humidity <= 100):
            raise ValueError("感測數值超出有效範圍")

        sensor_fail_count = 0
        sensor_fault = False
        env_alarm = temperature >= TEMP_LIMIT or humidity >= HUMIDITY_LIMIT

        return temperature, humidity

    except Exception as e:
        print("感測器讀取失敗，等待重試:", e)
        time.sleep(1)

        try:
            sensor.measure()
            temperature = sensor.temperature()
            humidity = sensor.humidity()

            if not (-40 <= temperature <= 80 and 0 <= humidity <= 100):
                raise ValueError("感測數值超出有效範圍")

            sensor_fail_count = 0
            sensor_fault = False
            env_alarm = temperature >= TEMP_LIMIT or humidity >= HUMIDITY_LIMIT

            print("感測器重試成功！")
            return temperature, humidity

        except Exception as e:
            sensor_fail_count += 1
            print("重試失敗，連續失敗次數:", sensor_fail_count, e)

            if sensor_fail_count >= SENSOR_FAIL_LIMIT:
                if not sensor_fault:
                    print("警告：DHT11 感測器故障！")
                sensor_fault = True

            return None, None

# ===== 10. 發布感測資料 =====
def publish_sensor(temperature, humidity):
    if mqtt_client is None:
        return

    try:
        data = {
            "temperature": temperature,
            "humidity": humidity
        }

        payload = ujson.dumps(data)
        mqtt_client.publish(TOPIC_SENSOR, payload, qos=1)
        print("已發布:", payload)

    except Exception as e:
        print("MQTT 發布失敗:", e)
        disconnect_mqtt()

# ===== 11. 主程式 =====
def main():
    global last_sensor_time, wifi_was_connected

    print("===== IoT Sentinel 啟動 =====")
    wlan.active(True)
    connect_wifi()

    while True:
        now = time.ticks_ms()

        # Wi-Fi 連線管理
        if not wlan.isconnected():
            disconnect_mqtt()
            connect_wifi()

        # Wi-Fi 狀態提醒
        if wlan.isconnected() and not wifi_was_connected:
            print("Wi-Fi 連線成功！")
            wifi_was_connected = True

        elif not wlan.isconnected() and wifi_was_connected:
            print("Wi-Fi 已斷線！")
            wifi_was_connected = False

        # MQTT 連線管理
        if wlan.isconnected() and mqtt_client is None:
            connect_mqtt()

        # MQTT 接收訊息
        if mqtt_client is not None:
            try:
                mqtt_client.check_msg()
            except Exception as e:
                print("MQTT 接收錯誤:", e)
                disconnect_mqtt()

        # 每 10 秒讀取一次感測器
        if time.ticks_diff(now, last_sensor_time) >= SENSOR_INTERVAL:
            last_sensor_time = now
            temperature, humidity = read_sensor()

            if temperature is not None:
                print("溫度:", temperature, "°C")
                print("濕度:", humidity, "%")
                publish_sensor(temperature, humidity)
            else:
                print("本次感測資料無效，不發布資料")

        # 更新 LED 與蜂鳴器
        now = time.ticks_ms()
        update_led()
        update_buzzer(now)

        time.sleep_ms(50)

# ===== 12. 啟動與停止清理 =====
try:
    main()

except KeyboardInterrupt:
    print("收到停止指令！")

except Exception as e:
    print("程式發生錯誤:", e)

finally:
    print("正在關閉硬體輸出...")

    red_led.value(0)
    green_led.value(0)
    buzzer.duty_u16(0)
    buzzer.deinit()

    disconnect_mqtt()
    print("硬體輸出已關閉！")
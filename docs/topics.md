\# IoT Sentinel — MQTT Topic 規劃



\## 1. MQTT Broker



\- Broker：Mosquitto

\- 通訊協定：MQTT

\- Port：1883

\- QoS：1



\## 2. Topic 規劃



| Topic | 傳送方向 | Payload | 用途 |

|---|---|---|---|

| `home/iot/device01/sensor` | ESP32 → Python、Node-RED | JSON | 傳送溫度與濕度 |

| `home/iot/device01/alarm` | Python → ESP32 | `ALARM\_ON` / `ALARM\_OFF` | 控制警報 |



\## 3. 感測資料格式



```json

{

&#x20; "temperature": 26.0,

&#x20; "humidity": 55.0

}

```



\## 4. QoS 與 Retain



\- QoS 1：確保訊息至少送達一次，適合本專題的感測資料與警報指令。

\- Retain：設定為 false，不保留舊訊息作為新訂閱者的最新狀態。



\## 5. 異常判斷



\- 溫度大於或等於 30°C：溫度異常。

\- 濕度大於或等於 60%：濕度異常。

\- 超過 30 秒沒有收到感測資料：判定設備可能離線。



\## 6. 警報指令



\- `ALARM\_ON`：開啟 ESP32 警報。

\- `ALARM\_OFF`：關閉 ESP32 警報。


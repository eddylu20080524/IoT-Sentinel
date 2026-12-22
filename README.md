\# IoT Sentinel — 居家 IoT 設備安全監控與異常偵測系統



\## 一、專題介紹



IoT Sentinel 是一套居家 IoT 設備安全監控與異常偵測系統，透過 ESP32 與 DHT11 感測器收集環境溫度及濕度，利用 MQTT 傳送資料至 Python 監控程式與 Node-RED Dashboard。



當溫度、濕度超過設定門檻，或設備長時間沒有回傳資料時，系統會發出警示，並可透過 MQTT 控制 ESP32 的 LED 與蜂鳴器。



\## 二、使用情境



使用者希望隨時掌握家中環境狀態，並在感測器數值異常或設備可能離線時收到通知，以便及早檢查設備。



\## 三、系統功能



1\. 即時收集溫度與濕度。

2\. 透過 MQTT 傳送感測資料。

3\. 使用 Python 判斷環境數值是否異常。

4\. 偵測超過 30 秒未收到資料的情況。

5\. 將感測紀錄保存為 CSV。

6\. 提供歷史資料查詢。

7\. 使用 Node-RED Dashboard 顯示溫度與濕度。

8\. 透過 MQTT 控制 ESP32 LED 與蜂鳴器。



\## 四、硬體材料與接線



| 硬體 | 接線 | 用途 |

|---|---|---|

| ESP32-WROOM-32 | 主控制板 | 資料處理與 MQTT 通訊 |

| DHT11 | DATA → GPIO4 | 溫濕度感測 |

| RGB LED 紅色 | GPIO25，串接 220Ω 電阻 | 異常警示 |

| RGB LED 綠色 | GPIO26，串接 220Ω 電阻 | 正常狀態 |

| RGB LED 共用腳 | GND | 電路接地 |

| 蜂鳴器 | I/O → GPIO18 | 聲音警示 |

| 蜂鳴器 VCC/GND | 3.3V/GND | 供電 |



\## 五、系統架構



ESP32 + DHT11

→ Wi-Fi

→ Mosquitto MQTT Broker

→ Python 監控程式 / Node-RED Dashboard



Python 也會透過 MQTT 發送警報指令給 ESP32。



\## 六、MQTT Topic 規劃



| Topic | 傳送方向 | 用途 |

|---|---|---|

| `home/iot/device01/sensor` | ESP32 → Python、Node-RED | 傳送溫濕度資料 |

| `home/iot/device01/alarm` | Python → ESP32 | 傳送警報控制指令 |



\- QoS：1

\- Retain：false

\- Broker Port：1883



\## 七、異常判斷規則



| 項目 | 判斷條件 |

|---|---|

| 溫度異常 | 大於或等於 30°C |

| 濕度異常 | 大於或等於 60% |

| 設備離線 | 超過 30 秒未收到資料 |



\## 八、安裝與執行方式



\### 1. Python 環境



安裝 Python 3.12 以上版本與 uv。



在專題根目錄執行：



```powershell

uv sync --project src

uv run --project src src/main.py

```



\### 2. MQTT Broker



安裝 Mosquitto，並確認 Broker 已啟動。



請依照實際電腦的網路設定，確認 ESP32、Python 與 Node-RED 使用相同的 Broker IP。



\### 3. ESP32



使用 Thonny 將 ESP32 程式燒錄至開發板，確認 Wi-Fi 與 MQTT 連線成功。



\### 4. Node-RED



啟動 Node-RED，匯入 `node-red/flow.json`，部署流程。



Dashboard 網址：



`http://localhost:1880/dashboard`



\## 九、資料夾結構



```text

D1546569\_呂家銘/

├── README.md

├── .gitignore

├── slides/

├── video/

├── src/

│   ├── main.py

│   ├── utils.py

│   ├── pyproject.toml

│   └── uv.lock

├── esp32/

│   ├── main.py

│   └── wifi\_config.example.py

├── node-red/

│   └── flow.json

└── docs/

&#x20;   └── topics.md

```



\## 十、已知限制與未來改進



1\. 目前使用單一 ESP32 與單一感測器。

2\. MQTT Broker 目前運作於區域網路。

3\. 未來可增加多設備監控及長期統計。

4\. 未來可加入更完整的設備狀態管理與通知功能。



\## 十一、AI 使用說明



本專題使用 ChatGPT 協助程式架構規劃、程式碼撰寫與文件整理。實際程式由專題製作者進行修改、執行與硬體測試，並確認 ESP32、MQTT、Python 及 Node-RED 的整合功能。



\## 十二、參考資料



\- MicroPython 官方文件：https://docs.micropython.org/

\- Paho MQTT Python 文件：https://eclipse.dev/paho/files/paho.mqtt.python/html/

\- Node-RED 官方文件：https://nodered.org/docs/

\- MQTT 官方網站：https://mqtt.org/


# CamPhotoscan — 設備多角度拍攝站 (Python + HTML)

## Context
用戶需要一個可在任何 Windows 10/11 電腦上運行的拍攝工具：webcam 即時畫面顯示在 HTML 頁，
自動辨識被拍設備（電話 / 手錶 / 平板…），按產品類型每 3 秒自動拍 4–12 張不同角度，
最後拍 A4 紙上的 W-Bill No（自動讀條碼/QR，可手動改正），並以
`<根目錄>\<WBillNo>_<DATETIME>\<WBillNo>_<DATETIME>_<n>.jpg` 儲存。免費、離線、可自訂。

已確認的決定：
- 架構：**Python (OpenCV) 控制鏡頭 + 本機 HTML 介面**（stdlib `http.server`，不用 Flask / tkinter）
- W-Bill No：**OpenCV 讀條碼/QR，自動填入輸入框，用戶可改正後確認；讀不到就手動輸入**
- 辨識：**YOLOv8n ONNX + OpenCV DNN**，下拉選單可手動改正；模型不存在時自動退回手動選擇
- 存放：**每單一個子資料夾**
- 損壞：**員工手動標記**（不做 AI），結果存入每單 `result.json`
- MSSQL：IMEI / Ticket No 通常拍攝後約一天才入 DB → 拍攝時**不**查 DB；之後由「同步」功能
  用 WBillNo（一對一）去 MSSQL 取回 IMEI/Ticket 寫入 `result.json`，HTML 提供「搜尋」頁讓員工
  用 WBill / IMEI / Ticket 任一個快速找到該設備的相片資料夾。DB 只讀；連線字串和查詢 SQL 放 config 日後填。

項目目錄目前是空的（只有 .git），全部新建。依賴：`opencv-python>=4.8`、`numpy`、`pyodbc`（只用於 MSSQL 同步；未安裝或連不上時該功能自動停用，拍攝不受影響）。

## 文件結構
```
CamPhotoscan/
├─ start.bat              # 檢查/建立 venv、pip install、啟動 server、自動開瀏覽器
├─ requirements.txt       # opencv-python>=4.8, numpy, pyodbc  (dev: pytest)
├─ config.json            # 根目錄、相機 index、解像度、間隔秒數、各產品張數、損壞選項、mssql (UI 可改並回寫)
├─ app/
│  ├─ main.py             # 入口：載入 config、logging、啟動 camera + server、webbrowser.open
│  ├─ camera.py           # CameraThread：cv2.VideoCapture(idx, cv2.CAP_DSHOW)，背景讀幀、lock 保存最新幀、斷線重連
│  ├─ detector.py         # YOLO ONNX 推理 + 類型判斷
│  ├─ barcode.py          # cv2.barcode.BarcodeDetector + cv2.QRCodeDetector，回傳文字
│  ├─ session.py          # 拍攝流程狀態機（背景 thread）
│  ├─ storage.py          # 檔名/資料夾命名、非法字元清理、暫存→正式改名、讀寫 result.json
│  ├─ db_sync.py          # MSSQL 只讀同步：用 WBillNo 取 IMEI/Ticket 填入 result.json
│  ├─ search.py           # 掃描根目錄 result.json 建記憶體索引，按 WBill/IMEI/Ticket 搜尋
│  └─ server.py           # ThreadingHTTPServer：靜態頁、MJPEG 串流、JSON API
├─ web/index.html         # 單一 HTML（內嵌 CSS/JS）
├─ web/demo.html          # Step 1 純瀏覽器 demo
├─ models/yolov8n.onnx    # 一次性取得，之後複製到其他電腦即可離線使用
├─ tools/get_model.py     # 一次性下載/匯出 yolov8n.onnx（可用 ultralytics export，僅開發機需要）
├─ logs/app.log, logs/PROCESS_LOG.txt
└─ tests/                 # pytest：storage、detector 分類規則、session 狀態轉換、db_sync
```

## 核心設計

### 1. 相機 (camera.py)
- `CAP_DSHOW` 後端（Win10/11 開啟快、穩定），預設 1920×1080，可在 config 設定。
- 背景 thread 持續讀幀；`get_frame()` 回傳最新幀副本。供 MJPEG 串流 (`/stream`，`multipart/x-mixed-replace`，約 15fps、縮小至 960px 寬) 和拍照（用全解像度）。
- `/api/cameras` 掃描 index 0–4 讓用戶在 UI 選擇鏡頭。

### 2. 設備辨識 (detector.py)
- `cv2.dnn.readNetFromONNX("models/yolov8n.onnx")`，640×640 輸入，解析 `(1,84,8400)` 輸出 + NMS。
- COCO 類別對應：`cell phone`→電話/平板、`laptop`→手提電腦、`clock`→手錶、`tv`/`laptop` 大屏→平板。
- 電話 vs 平板：用 bounding box 長邊佔畫面比例 + 長寬比判斷（閾值放 config 可調）。手錶：`clock` 或小物件 + 接近正方形。
- 連續 5 幀結果一致才確定，避免跳動；顯示信心度。
- 模型缺失或載入失敗 → `available=False`，UI 只顯示手動下拉，不會令程式崩潰。

### 3. 拍攝流程 (session.py 狀態機)
```
IDLE → DETECTING → READY(顯示類型+張數，可改) → CAPTURING(i/N，3 秒倒數)
     → WBILL(提示放 A4 紙，持續掃條碼) → WBILL_CAPTURED(輸入框預填 + 損壞標記，用戶確認)
     → SAVED → IDLE
```
- 張數按 config：`phone:6, watch:4, tablet:8, laptop:12, other:6`（範圍 4–12，UI 可即時改）。
- 每張拍攝前顯示倒數 +「請轉動角度」提示，拍攝時畫面閃白 + 嗶聲。
- W-Bill No 最後才知道：相片先存到 `<根目錄>\_pending\<session_id>\`，確認後一次過改名搬到正式資料夾；A4 紙相片為最後編號 (N+1)。
- 隨時可「取消」（刪除暫存）或「重拍上一張」。

### 4. W-Bill No (barcode.py)
- WBILL 狀態下每 ~300ms 嘗試 `cv2.barcode.BarcodeDetector` 及 `cv2.QRCodeDetector`。
- 連續 2 次相同結果 → 自動拍 A4 相片並預填輸入框；亦可按「拍 A4」手動拍後自行輸入。
- 檔名清理：移除 `\/:*?"<>|` 及前後空白；空值不允許儲存。

### 5. 儲存 (storage.py)
- DATETIME 格式 `YYYYMMDD_HHMMSS`（以按「開始」的時間為準）。
- 例：`C:\Photos\PHOTOSCAN\W123456_20261130_143005\W123456_20261130_143005_1.jpg`
- 根目錄不存在時自動建立；同名資料夾已存在則加 `_2`。JPEG 品質 95。
- 每單資料夾另存 `result.json`：
  ```json
  {"wbill":"W123456","datetime":"20261130_143005","station":"PC-NAME","device_type":"phone",
   "detected_type":"phone","detect_conf":0.87,"photos":["..._1.jpg"],"wbill_photo":"..._7.jpg",
   "damage":{"grade":"minor","types":["scratch"],"photos":[2,5],"note":"背面刮花"},
   "imei":null,"ticket_no":null,"db_synced_at":null}
  ```
- 每單寫一行到 `logs/PROCESS_LOG.txt`（W-Bill、類型、張數、損壞等級、路徑、耗時）；錯誤寫 `logs/app.log`。

### 5a. 損壞手動標記
- 確認儲存前，介面顯示本單所有縮圖 + 損壞區：
  - 等級（必選，預設「無損」）：無損 / 輕微 / 嚴重
  - 類型（多選）：裂屏、屏幕刮花、機身刮花、凹位/變形、背殼破裂、鏡頭損壞、其他
  - 點選縮圖標記「哪幾張可見損壞」（紅框）；備註文字框
- 存入 `result.json`；可在搜尋頁事後修改。選項清單放 config。（日後可作為訓練 AI 的資料。）

### 5b. MSSQL 同步 (db_sync.py) — 只讀
- config：
  ```json
  "mssql": {"enabled": false,
    "conn_str": "DRIVER={ODBC Driver 18 for SQL Server};SERVER=...;DATABASE=...;UID=...;PWD=...;TrustServerCertificate=yes",
    "query": "SELECT IMEI, TicketNo FROM <表名> WHERE WBillNo = ?",
    "sync_every_minutes": 60, "lookback_days": 14}
  ```
  （Win10/11 內建 `{SQL Server}` 驅動亦可用。）
- 啟動時 + 每 N 分鐘 + 「立即同步」按鈕：找出最近 `lookback_days` 內 `imei` 仍為空的 result.json，用參數化查詢取 IMEI/Ticket，寫回 result.json 和 `db_synced_at`。
- 不改資料夾/檔名（WBill 為唯一 Key）。DB 連不上 → 記 log、介面顯示「DB 離線」，下次再試。

### 5c. 搜尋頁 (search.py + HTML 第二分頁)
- 輸入 WBill / IMEI / Ticket（部分字串亦可）→ 列出：縮圖、類型、損壞等級、拍攝時間、IMEI、Ticket。
- 「開啟資料夾」→ `explorer.exe` 開啟；可放大檢視相片、修改損壞標記。
- 啟動時掃描所有 result.json 建記憶體索引，儲存/同步後即時更新；標示「待同步」。

### 6. HTML 介面 (web/index.html)
- 兩個分頁：「拍攝」和「搜尋」。
- 左：即時畫面 `<img src="/stream">` + 辨識框/倒數疊加層。
- 右：根目錄、鏡頭選擇、類型 + 下拉改正、張數、間隔、[開始] [取消] [重拍上一張]、W-Bill 輸入 + [確認儲存]、縮圖列、狀態訊息。
- 每 300ms 輪詢 `/api/status`；中文介面；空白鍵=開始、Enter=確認。

### API (server.py)
`GET /`、`GET /stream`、`GET /api/status`、`GET /api/cameras`、`GET/POST /api/config`、
`POST /api/start {type?, count?}`、`POST /api/cancel`、`POST /api/retake`、
`POST /api/wbill/capture`、`POST /api/wbill/confirm {wbill, damage}`、`GET /api/thumb/<n>`、
`GET /api/search?q=`、`GET /api/photo?folder=&file=`（限根目錄內，防路徑穿越）、`POST /api/damage`、
`POST /api/open-folder`、`POST /api/db/sync`、`GET /api/db/status`。
只綁定 `127.0.0.1`，port 預設 8765（被佔用時自動 +1）。

## 部署到其他 Windows 10/11
- A：複製整個資料夾，雙擊 `start.bat`（需 Python 3.9+；bat 自動建 venv 及安裝依賴）。
- B（可選）：PyInstaller 打包成 `CamPhotoscan.exe`，目標電腦免裝 Python。

## 實施步驟（逐步完成、逐步測試）
1. **Demo HTML** `web/demo.html`：純瀏覽器（Edge/Chrome），webcam 畫面、手動選類型、每 3 秒自動拍、拍 A4、手動輸入 W-Bill、用 File System Access API 存到所選資料夾（正確命名）。
2. Python server + OpenCV 鏡頭 + 儲存
3. YOLO 設備辨識
4. 條碼/QR 讀 W-Bill
5. 損壞手動標記 + result.json
6. MSSQL 同步 + 搜尋頁
7. （可選）PyInstaller 打包

## 驗證
1. `pytest tests/ -v`：檔名清理/命名、`_2` 衝突、暫存→正式改名、分類閾值、狀態機、db_sync（mock pyodbc）。
2. `start.bat` → 瀏覽器開 `http://127.0.0.1:8765`，即時畫面流暢。
3. 實機：放電話 → 顯示「電話」→ 開始 → 6 張 → 放條碼 A4 → 自動讀 W-Bill → 確認 → 資料夾有 7 張正確命名 jpg + result.json，`_pending` 已清空。
4. 手錶、平板、手動改類型、刪除模型後手動模式、拔 webcam 重連。
5. 損壞標記存檔及事後修改。
6. MSSQL「立即同步」後，搜尋頁用 IMEI / Ticket 找回對應 W-Bill 資料夾；DB 離線不崩潰。
7. 檢查 `logs/PROCESS_LOG.txt`、`logs/app.log`。

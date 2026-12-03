# CamPhotoscan — 對話紀錄摘要 (2026-11-30)

## 需求
- 單一 HTML 頁，Win10/11 可用，保持顯示 webcam 畫面，拍攝電話/手錶/平板等設備
- 自動辨識設備，每 3 秒拍一張，按產品拍 4–12 張不同角度
- 最後拍 A4 紙上的 W-Bill No
- 可自訂根目錄，例如 `C:\Photos\PHOTOSCAN\`
- 檔名：`WBillNo_DATETIME_1.jpg`，每單一個資料夾

## 已確認的決定
| 項目 | 決定 |
|---|---|
| 架構 | Python (OpenCV) 控制鏡頭 + 本機 HTML 介面 |
| W-Bill No | OpenCV 讀條碼/QR 自動填入，可手動改正 |
| 設備辨識 | YOLOv8n ONNX + 手動改正 |
| 存放 | 每單一個子資料夾 |
| 損壞 | 員工手動標記（不做 AI） |
| MSSQL | IMEI/Ticket 拍攝後約一天才入 DB → 之後用 WBill 同步，搜尋頁可用 WBill/IMEI/Ticket 找相片；一對一；連線及 SQL 寫在 config 日後填 |

完整計劃見 [PLAN.md](PLAN.md)。

## 進度
- [x] Step 1：`web/demo.html`（純瀏覽器 demo：webcam、手動選類型、每 3 秒自動拍、拍 A4、輸入 W-Bill、存到所選資料夾）— **待用戶測試**
- [x] Step 1b：`web/demo_en.html` 英文版 + 紅字即時辨識 (TF.js COCO-SSD: Mobile/Watch/Tablet/Laptop) + 手機支援；`tools/serve_https.py` 自簽 HTTPS 讓 iOS/Android 同 Wi-Fi 開啟 (2026-12-01) — **待用戶測試**
- [x] Step 1c：demo_en.html — W-Bill 自動掃描 (ZXing 條碼/QR，讀不到用 Tesseract OCR) + PC 儲存直接寫入記住的資料夾 `<WBill>_<YYYYMMDD_HHMMSS>` (2026-12-02) — **待用戶測試**
- [ ] Step 2：Python server + OpenCV 鏡頭 + 儲存
- [ ] Step 3：YOLO 設備辨識
- [ ] Step 4：條碼/QR 讀 W-Bill
- [ ] Step 5：損壞手動標記 + result.json
- [ ] Step 6：MSSQL 同步 + 搜尋頁
- [ ] Step 7：（可選）PyInstaller 打包

## 下次繼續
告訴 Claude：「讀 docs/CHAT_NOTES.md 和 docs/PLAN.md，繼續下一步」。

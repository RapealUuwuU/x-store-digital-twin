# Demo 操作手冊（10–15 分鐘）

## 上台前檢查

- [ ] 檢視器（Omniverse／usdview）能開 `SmartRetail_USD/main_store.usda`
- [ ] 腳本五支都跑過，驗證 自訂 27 項檢查全數通過
- [ ] 備案檔案在手邊：`reports/dashboard.html`、圖表、截圖、隨身碟一份
- [ ] 投影解析度測試，字體夠大

## 操作順序（邊做邊講）

1. **門市全景**（1 分）：打開 main_store.usda，介紹 2 走道 3 貨架 1 端架，
   點一個商品看屬性面板的 retail:sku／price／stock。
2. **圖層堆疊**（2 分）：開 Layer Stack，指出 ops_alerts 最強、
   資產規範最弱，說明 LIVRPS 與部門分工。
4. **Variant 切換**（2 分）：終端機跑 `python scripts/switch_season.py Holiday_Sale`
   後回 usdview 按 Ctrl+R：招牌變紅、布條出現；再跑 Normal_Day 切回來。
   （usdview 的 Interpreter 若打不開，用這支腳本一樣能演）
3. **非破壞性覆寫證明**（2 分）：看 BEV-004 價格 $31.20，
   終端機跑 `python scripts/demo_promo_proof.py`：關閉行銷圖層後
   價格恢復 $39、包裝變回藍色。這是全場最重要的一幕，講慢一點。
5. **CSV 模擬 POS 匯入**（3 分）：終端機跑 `python scripts/sync_inventory.py`，
   回檢視器按 Ctrl+R 重載：BEV-002 消失（缺貨）、
   BEV-003／SNK-002 紅色警示、FRS-001 黃色即期警示。
   同時秀盤點表 82 件、$2,904.20。
6. **24 小時回放**（2 分）：拖時間軸 0 → 14（補貨）→ 23，
   商品縮放與庫存數字跟著變。講清楚：第 0 幀是開店庫存、第 23 幀是打烊盤點值，等於 POS 快照。
7. **驗證與稽核**（2 分）：跑 validate_stage.py 秀 自訂 27 項檢查全數通過，
   開 lineage_audit.txt 指 BEV-004 價格來源是行銷圖層。
8. **收尾**（1 分）：限制與展望，進 Q&A。

## 備案（出事時）

- 檢視器打不開／卡頓：切 `reports/dashboard.html`＋圖表＋截圖講，
  並開 `layers/marketing_promo.usda` 原始碼講 over 邏輯。
- 腳本執行失敗：秀預先產生的 reports/ 報表與終端機截圖，
  說明資料流，不現場 debug 超過 1 分鐘。
- 被問到沒實作的功能（Payloads 等）：誠實說列在展望，
  本次進階亮點是 TimeSamples、警示材質、驗證與稽核。

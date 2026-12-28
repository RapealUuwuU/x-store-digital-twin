# X-Store Digital Twin — 智慧零售虛擬門市與動態貨架管理系統

元宇宙與虛擬電商期末分組專案。基礎版規格完整實作，並加入進階亮點：
24 小時 TimeSamples 營運回放、UsdShade 低庫存／即期警示材質、
自訂合規檢查器（Validator）與屬性來源稽核（Lineage Audit）。

核心精神：**資料治理與跨部門非破壞性協作**，而非單一 3D 檔案。
空間設計、商品陳列、行銷企劃、營運系統各自擁有獨立圖層，
透過 LIVRPS 強度順序合成，任何部門的修改都不破壞底層資產。

## 快速開始

```bash
pip install -r requirements.txt
cd SmartRetail_USD
python scripts/build_starter_scene.py   # 建立資產庫與部門圖層
python scripts/sync_inventory.py        # 同步 POS 庫存、產生警示圖層與報表
python scripts/validate_stage.py        # 自訂合規檢查（Schema／空間／毛利）
python scripts/audit_lineage.py         # 價格來源稽核
python scripts/make_charts.py           # 圖表與營運儀表板
python scripts/switch_season.py Holiday_Sale  # Demo：切換節慶陳列變體
python scripts/demo_promo_proof.py      # Demo：非破壞性覆寫證明
```

開啟場景：用 usdview 或 NVIDIA Omniverse 開 `SmartRetail_USD/main_store.usda`。
沒有檢視器時，先開 `SmartRetail_USD/reports/dashboard.html` 看營運總覽。

## 目錄結構

```
SmartRetail_USD/
├── assets/     基礎資產庫（唯讀底層）：貨架、飲料/零食/生鮮商品、材質庫、共用規範 class
├── layers/     部門圖層：store_layout / merchandising / sim_timeseries /
│               marketing_promo / ops_alerts（由弱到強）
├── data/       products.json、inventory_update.csv（POS）、promo_rules.json、hourly_sales.csv
├── scripts/    build_starter_scene / sync_inventory / validate_stage / audit_lineage / make_charts
├── reports/    盤點表、補貨單、驗證報告、稽核軌跡、圖表、儀表板
└── main_store.usda   總裝場景入口（subLayers + 燈光 + 時間軸 0-23）
docs/           專案報告、交接文件、簡報大綱與講稿、Demo 操作手冊、QA 預答
screenshots/    Demo 截圖放這裡（組員補）
```

## 目前成果（實測）

- 10 個 SKU、3 座貨架、2 條走道、促銷端架（Native Instancing 12 罐）
- CSV 模擬 POS 匯入後：架上 82 件、總價值 $2,904.20；BEV-002 缺貨自動隱藏，
  BEV-003／SNK-002 低庫存紅色警示，FRS-001 即期黃色警示
- 行銷圖層以 `over` 將 BEV-004、SNK-001 打 8 折並切換金裝包裝；
  關閉該圖層後價格與包裝無損恢復（已實測）
- 自訂合規檢查 自訂 27 項檢查全數通過（Schema、毛利、空間邊界）

## 文件

- [專案報告](docs/專案報告.md)
- [交接文件（組員先看這份）](docs/交接文件.md)
- [簡報大綱與講稿](docs/簡報大綱與講稿.md)
- [Demo 操作手冊](docs/Demo操作手冊.md)
- [QA 預答](docs/QA預答.md)

參考：[NVIDIA Learn OpenUSD](https://docs.nvidia.com/learn-openusd/latest/index.html)

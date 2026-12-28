# Claude 審核包：X-Store Digital Twin 期末專案

> 用法：整份貼給 Claude，請它找錯。不要讓它開連結或 clone，它只需要讀這份文字。

---

你是一位嚴格的 OpenUSD 專案審核者。以下是一個大學課程期末專案的完整摘要，
請你挑錯：規格缺項、技術錯誤、過度宣稱、Demo 會出包的地方、報告邏輯漏洞。
不要客套，直接列問題與修正建議；沒問題的項目也明說通過。

## 專案背景

- 課程：元宇宙與虛擬電商（OpenUSD 單元），期末分組專案，2026-12-29 上台報告
- 題目：X-Store Digital Twin 智慧零售虛擬門市與動態貨架管理系統
- 核心概念：資料治理與跨部門非破壞性協作，不是純 3D 美術
- 規格分基礎版與進階版；本專案基礎版做滿，進階挑亮點實作

## 基礎版規格（評分權重）

- 場景階層與模組化 30%：assets/ 貨架＋至少 3 種商品、defaultPrim、
  Model Kinds（component/assembly/group）、retail:sku/price/stock 自訂屬性
- 變體集與非破壞性覆寫 25%：layers/ store_layout、merchandising、
  marketing_promo（over 覆寫）；雙層 Variant Sets（商品 Packaging、貨架 Season_Layout）
- Python 自動化與資料整合 25%：data/inventory_update.csv；
  scripts/build_starter_scene.py、sync_inventory.py（缺貨 Inactive、盤點報表）
- Demo 與報告 20%：10–15 分鐘，展示圖層開關、變體切換、腳本後重載、
  關閉行銷圖層價格無損恢復、LIVRPS 說明

## 進階版規格（加分）

- _base_schemas.usda class＋inherits、materials.usda UsdShade 語意材質、
  生鮮資產、擴充屬性 cost/safety_stock/expiry_date/supplier_id/tax_rate
- sim_timeseries.usda 24 小時 TimeSamples、最高權重 ops_alerts.usda
- promo_rules.json、hourly_sales.csv、validate_stage.py、
  audit_lineage.py（GetPropertyStack）、reports 三件、時間軸 0–23

## 實際實作

- 場景：2 條走道、3 座貨架（飲料/零食/生鮮）、促銷端架（Native Instancing 12 罐裝飾飲料）
- 商品：10 個 SKU（BEV-001~004、SNK-001~003、FRS-001~003），分散各層陳列
- 圖層強度由強到弱：ops_alerts > marketing_promo > sim_timeseries >
  merchandising > store_layout > _base_schemas
- main_store.usda：subLayers 組合、時間軸 0–23、DistantLight＋DomeLight、/Materials 引用材質庫
- 腳本 7 支：build_starter_scene、sync_inventory、validate_stage、
  audit_lineage、make_charts、switch_season（Demo 變體切換）、
  demo_promo_proof（Demo 非破壞性證明）
- 進階亮點：TimeSamples 24 小時庫存＋縮放回放、UsdShade 低庫存紅/即期黃警示材質、
  Validator（Schema/毛利/空間邊界）、Lineage Audit（GetPropertyStack）
- 營運儀表板 dashboard.html＋3 張 SVG 圖表

## 實測結果（乾淨重跑＋實機 usdview 驗證）

- 五支主腳本依序可跑；刪掉 sim/ops 圖層後重建成功
- POS 同步後盤點：架上 82 件、總價值 $2,904.20
- BEV-002 氣泡水庫存 0 → Inactive 自動隱藏
- BEV-003 冷泡茶 4 < 安全庫存 6 → 紅色警示；SNK-002 巧克力棒 3 < 8 → 紅色警示
- FRS-001 鮮奶效期 2026-12-30 → 黃色即期警示
- 促銷覆寫：BEV-004 $39 → $31.20、SNK-001 $25 → $20，包裝切 Promo_Gold
- 關閉 marketing_promo 圖層：價格與包裝無損恢復（腳本實證）
- 合規驗證 27/27 PASS；Lineage Audit 正確指出促銷價來自 marketing_promo、
  原價來自 merchandising
- usdview 實機：場景正常顯示、retail:price=31.2、Layer Stack 順序正確、
  缺貨商品灰掉、時間軸 0→23 縮放變化、Holiday_Sale 布條出現
- 已知環境限制：usdview 的 Interpreter 打不開，Variant 切換改用腳本＋Ctrl+R

## 誠實標示未實作（報告已列入限制與展望）

- Payloads 延遲載入、PointInstancer、Session Layer 沙盒
- 即時雲端 POS、商用上線
- retail:stock 是 int，不宣稱 TimeSamples 線性內插

## 請審核

1. 對照基礎版規格，有沒有缺項或做錯的地方？
2. 進階亮點的技術敘述有沒有錯誤或過度宣稱？
3. 圖層順序與 LIVRPS 講法是否正確？
4. Demo 流程（開場景→屬性→圖層→變體腳本→非破壞性證明→時間軸→儀表板）
   有沒有會出包的步驟？
5. 報告與簡報最容易被老師追問的 5 個問題是什麼？建議怎麼答？

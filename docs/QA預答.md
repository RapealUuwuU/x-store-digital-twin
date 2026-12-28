# QA 預答（老師可能問的問題）

**Q1：為什麼拆這麼多圖層，不塞一個檔案？**
多部門平行協作時，單一檔案會互相覆蓋。拆圖層後每部門只寫自己的檔案，
同一層級內由 subLayers 上下順序決定誰贏；LIVRPS 決定的是不同組合方式的強弱，衝突可預測、可稽核。

**Q2：over 和直接改原檔有什麼本質差別？**
over 只記錄「在某路徑覆寫某屬性」，不複製幾何、不改底層。
關掉行銷圖層，價格和包裝立刻恢復原狀；上游資產更新時覆寫也不會遺失。
我們 Demo 現場就證明給您看。

**Q3：LIVRPS 順序是什麼？我們的圖層誰最強？**
Local > Inherits > VariantSets > References > Payloads > Specializes。注意：ops_alerts 比 marketing_promo 強是 subLayers 上下順序決定的，不是 LIVRPS；LIVRPS 管的是不同組合方式之間誰贏。
圖層堆疊中 ops_alerts 最強（系統警示必須壓過一切），
往下依序 marketing_promo、sim_timeseries、merchandising、store_layout，
共用規範 class 最弱。

**Q4：雙層 Variant 會不會很吃記憶體？**
Variant 是同一資產的不同意見（opinion），不是複製整份幾何；
切換只是換合成結果。端架大量重複排面另外用 Native Instancing 共享原型。

**Q5：CSV 欄位如何對應到場景商品？**
以 retail:sku 為主鍵。同步腳本遍歷場景商品 Prim，讀 SKU 查 CSV，
更新庫存並產生警示圖層；找不到的 SKU 不會誤改其他商品。

**Q6：TimeSamples 資料量與時間軸怎麼處理？**
每 SKU 每小時一個關鍵格（24 格），寫入 retail:stock 與縮放。
整數庫存以階梯方式呈現，拖時間軸即回放；資料量小、播放流暢。

**Q7：instanceable 為什麼只用在端架？**
instance 內部不能做個別屬性覆寫，正式貨位需要各自的 SKU／價格／庫存，
所以只用在無商業屬性的裝飾排面，這是刻意的取捨。

**Q8：警示材質怎麼綁的？路徑失效會怎樣？**
ops_alerts 以 over 加 material:binding 指向材質庫的語意材質
（/Materials/Mat_Alert_LowStock 等）。綁定路徑在合成場景中驗證存在；
驗證器也會檢查商品狀態。

**Q9：驗證器抓什麼？真的抓得到錯誤嗎？**
三類：Schema 完整性、負毛利（促銷價低於成本）、空間越界（BBoxCache）。
目前 自訂 27 項檢查全數通過；把 promo_rules 折扣改到低於成本再跑同步，
驗證器就會 FAIL，可以現場示範。

**Q10：這是即時系統嗎？能直接商用嗎？**
不是。POS 是模擬 CSV 資料流，專案是驗證資料治理架構的 PoC 原型；
換上真實 POS API 即可延伸，但商用還需要權限控管與效能工程。

#!/usr/bin/env python3
"""POS 庫存同步 + 24 小時營運模擬 + 警示圖層產生（進階亮點）。

讀 data/inventory_update.csv、data/hourly_sales.csv、data/products.json，產出：
- layers/sim_timeseries.usda：retail:stock 與縮放的 TimeSamples（0-23 時）
- layers/ops_alerts.usda（最強圖層）：缺貨 Inactive、低庫存/即期警示材質綁定
- reports/inventory_report.csv：架上盤點表（含促銷後價格）
- reports/replenishment_order.csv：低於安全庫存的補貨建議單（依供應商分組）
執行：python scripts/sync_inventory.py
"""
import csv
import json
from datetime import date
from pathlib import Path

from pxr import Gf, Sdf, Usd, UsdGeom

ROOT = Path(__file__).resolve().parent.parent
DATA, LAYERS, REPORTS = ROOT / "data", ROOT / "layers", ROOT / "reports"
DEMO_DATE = date(2026, 12, 29)  # 上台日；即期判定以此日為基準（<=2 天警示）


def slot_path(p):
    return f"/Store/{p['aisle']}/{p['shelf']}/Slot_{p['sku'].replace('-', '')}"


def fresh_stage(path, default_prim="Store"):
    if path.exists():
        path.unlink()
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    stage.GetRootLayer().defaultPrim = default_prim
    return stage


def main():
    products = json.loads((DATA / "products.json").read_text(encoding="utf-8"))
    by_sku = {p["sku"]: p for p in products}
    with open(DATA / "inventory_update.csv", encoding="utf-8") as f:
        updates = {r["sku"]: r for r in csv.DictReader(f)}
    hourly = {}
    with open(DATA / "hourly_sales.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            hourly.setdefault(r["sku"], {})[int(r["hour"])] = int(r["stock"])

    # ---- sim_timeseries：TimeSamples（庫存 + 依庫存縮放，模擬貨架豐滿程度）----
    sim = fresh_stage(LAYERS / "sim_timeseries.usda")
    for p in products:
        over = sim.OverridePrim(slot_path(p))
        stock_attr = over.CreateAttribute("retail:stock", Sdf.ValueTypeNames.Int)
        scale_attr = over.CreateAttribute("xformOp:scale", Sdf.ValueTypeNames.Float3)
        series = hourly[p["sku"]]
        peak = max(series.values()) or 1
        for hour in range(24):
            stock = series[hour]
            stock_attr.Set(stock, Usd.TimeCode(hour))
            factor = p["scale"] * (0.65 + 0.35 * stock / peak) if stock > 0 else p["scale"] * 0.65
            scale_attr.Set(Gf.Vec3f(factor, factor, factor), Usd.TimeCode(hour))
    sim.GetRootLayer().Save()

    # ---- ops_alerts：缺貨隱藏 + 警示材質（系統自動產生，最高覆寫權重）----
    ops = fresh_stage(LAYERS / "ops_alerts.usda")
    alerts = []
    for p in products:
        u = updates[p["sku"]]
        stock, safety = int(u["new_stock"]), int(u["safety_stock"])
        expiry = date.fromisoformat(u["expiry_date"])
        days_left = (expiry - DEMO_DATE).days
        over = ops.OverridePrim(slot_path(p))
        if stock == 0:
            over.SetActive(False)
            alerts.append((p["sku"], p["name"], "缺貨 Inactive（自動隱藏）"))
        elif stock < safety:
            rel = over.CreateRelationship("material:binding")
            rel.SetTargets([Sdf.Path("/Materials/Mat_Alert_LowStock")])
            alerts.append((p["sku"], p["name"], f"低庫存警示（{stock} < 安全庫存 {safety}）"))
        elif days_left <= 2:
            rel = over.CreateRelationship("material:binding")
            rel.SetTargets([Sdf.Path("/Materials/Mat_Alert_Expiring")])
            alerts.append((p["sku"], p["name"], f"即期警示（{u['expiry_date']} 到期，剩 {days_left} 天）"))
    ops.GetRootLayer().Save()

    # ---- 盤點報表：讀合成後場景（促銷價已覆寫、缺貨已隱藏）----
    stage = Usd.Stage.Open(str(ROOT / "main_store.usda"))
    rows, total_items, total_value = [], 0, 0.0
    print("=" * 72)
    print("📊 虛擬門市架上資產即時盤點報表（合成場景，TimeCode=23）")
    print("=" * 72)
    for p in products:
        prim = stage.GetPrimAtPath(slot_path(p))
        sku = prim.GetAttribute("retail:sku").Get()
        price = prim.GetAttribute("retail:price").Get()
        stock = prim.GetAttribute("retail:stock").Get(Usd.TimeCode(23))
        active = prim.IsActive()
        subtotal = stock * price if active else 0.0
        if active:
            total_items += stock
            total_value += subtotal
        rows.append([sku, p["name"], stock, price, round(subtotal, 2),
                     "上架" if active else "缺貨隱藏"])
        print(f"{sku} {p['name']:<10} 庫存 {stock:>2}  售價 ${price:>6.2f}  "
              f"小計 ${subtotal:>7.2f}  {'上架' if active else '缺貨隱藏'}")
    print("-" * 72)
    print(f"架上商品總件數：{total_items} 件 | 架上商品總價值：${total_value:.2f}")
    for sku, name, msg in alerts:
        print(f"⚠️  {sku} {name}：{msg}")

    REPORTS.mkdir(exist_ok=True)
    with open(REPORTS / "inventory_report.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sku", "name", "stock", "price", "subtotal", "status"])
        w.writerows(rows)

    # ---- 補貨建議單 ----
    with open(REPORTS / "replenishment_order.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["supplier_id", "sku", "name", "stock", "safety_stock", "suggested_order_qty"])
        for p in sorted(products, key=lambda x: x["supplier_id"]):
            u = updates[p["sku"]]
            stock, safety = int(u["new_stock"]), int(u["safety_stock"])
            if stock < safety:
                w.writerow([u["supplier_id"], p["sku"], p["name"], stock, safety,
                            safety * 2 - stock])
    print("✅ 已產生 sim_timeseries.usda、ops_alerts.usda、盤點表與補貨建議單")


if __name__ == "__main__":
    main()

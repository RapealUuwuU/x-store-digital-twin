#!/usr/bin/env python3
"""場景合規驗證器（進階亮點）：Schema 完整性、空間邊界、毛利防呆。

執行：python scripts/validate_stage.py
產出：reports/validation_report.json，終端印出 PASS/FAIL 摘要。
"""
import json
from pathlib import Path

from pxr import Usd, UsdGeom

ROOT = Path(__file__).resolve().parent.parent
STORE_BOUNDS = {"x": (-3.5, 3.5), "y": (0.0, 3.0), "z": (-2.0, 2.5)}


def main():
    stage = Usd.Stage.Open(str(ROOT / "main_store.usda"))
    cache = UsdGeom.BBoxCache(Usd.TimeCode(23), [UsdGeom.Tokens.default_])
    checks, seen_sku = [], set()

    def record(category, target, ok, detail):
        checks.append({"category": category, "target": target,
                       "status": "PASS" if ok else "FAIL", "detail": detail})

    for prim in stage.Traverse():
        # 只驗證正式貨位商品（排除 class 模板與端架裝飾罐）
        if "/Slot_" not in str(prim.GetPath()):
            continue
        sku_attr = prim.GetAttribute("retail:sku")
        if not sku_attr or not sku_attr.IsValid() or not sku_attr.Get():
            continue
        if prim.IsInstanceProxy():
            continue
        sku = sku_attr.Get()
        if sku in seen_sku:
            continue
        seen_sku.add(sku)
        price = prim.GetAttribute("retail:price").Get() or 0
        cost = prim.GetAttribute("retail:cost").Get() or 0
        record("schema", sku, bool(sku) and price > 0 and cost > 0,
               f"sku={sku} price={price} cost={cost}")
        record("margin", sku, price >= cost,
               f"售價 {price} vs 成本 {cost}" + ("" if price >= cost else "（負毛利！）"))
        if prim.IsActive():
            box = cache.ComputeWorldBound(prim).ComputeAlignedRange()
            lo, hi = box.GetMin(), box.GetMax()
            inside = (STORE_BOUNDS["x"][0] <= lo[0] and hi[0] <= STORE_BOUNDS["x"][1]
                      and lo[1] >= STORE_BOUNDS["y"][0] - 0.01 and hi[1] <= STORE_BOUNDS["y"][1]
                      and STORE_BOUNDS["z"][0] <= lo[2] and hi[2] <= STORE_BOUNDS["z"][1])
            record("spatial", sku, inside,
                   f"bbox min=({lo[0]:.2f},{lo[1]:.2f},{lo[2]:.2f}) "
                   f"max=({hi[0]:.2f},{hi[1]:.2f},{hi[2]:.2f})")

    passed = sum(1 for c in checks if c["status"] == "PASS")
    report = {"total": len(checks), "passed": passed, "failed": len(checks) - passed,
              "checks": checks}
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "validation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for c in checks:
        mark = "✅" if c["status"] == "PASS" else "❌"
        print(f"{mark} [{c['category']}] {c['target']}：{c['detail']}")
    print(f"\n驗證結果：{passed}/{len(checks)} PASS")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())

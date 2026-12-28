#!/usr/bin/env python3
"""屬性來源稽核（進階亮點）：用 GetPropertyStack 追蹤每個商品售價的覆寫來源。

執行：python scripts/audit_lineage.py
產出：reports/lineage_audit.txt
"""
import json
from pathlib import Path

from pxr import Usd

ROOT = Path(__file__).resolve().parent.parent


def slot_path(p):
    return f"/Store/{p['aisle']}/{p['shelf']}/Slot_{p['sku'].replace('-', '')}"


def main():
    products = json.loads((ROOT / "data" / "products.json").read_text(encoding="utf-8"))
    stage = Usd.Stage.Open(str(ROOT / "main_store.usda"))
    lines = ["X-Store 屬性來源稽核（Lineage Audit）",
             "追蹤 retail:price 的 LIVRPS 屬性堆疊：最上層 = 最終生效來源", "=" * 72]
    for p in products:
        prim = stage.GetPrimAtPath(slot_path(p))
        attr = prim.GetAttribute("retail:price")
        lines.append(f"\n{p['sku']} {p['name']}：最終售價 ${attr.Get():.2f}")
        for spec in attr.GetPropertyStack():
            layer = Path(spec.layer.identifier).name
            lines.append(f"  - {layer}：${spec.default:.2f}")
        stack = attr.GetPropertyStack()
        winner = Path(stack[0].layer.identifier).name if stack else "（無）"
        verdict = ("行銷圖層促銷覆寫生效" if winner == "marketing_promo.usda"
                   else "陳列圖層原價生效")
        lines.append(f"  → 生效來源：{winner}（{verdict}）")
    text = "\n".join(lines) + "\n"
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "lineage_audit.txt").write_text(text, encoding="utf-8")
    print(text)
    print("✅ 已產生 reports/lineage_audit.txt")


if __name__ == "__main__":
    main()

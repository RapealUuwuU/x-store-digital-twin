#!/usr/bin/env python3
"""非破壞性覆寫證明（Demo 用）：關閉行銷圖層，價格與包裝自動恢復。

執行：python scripts/demo_promo_proof.py
"""
from pathlib import Path

from pxr import Usd

ROOT = Path(__file__).resolve().parent.parent
TARGETS = ["/Store/Aisle_01/Shelf_A/Slot_BEV004", "/Store/Aisle_01/Shelf_B/Slot_SNK001"]


def snapshot(stage, label):
    print(label)
    for path in TARGETS:
        prim = stage.GetPrimAtPath(path)
        sku = prim.GetAttribute("retail:sku").Get()
        price = prim.GetAttribute("retail:price").Get()
        packaging = prim.GetVariantSets().GetVariantSet("Packaging").GetVariantSelection()
        print(f"  {sku}：售價 ${price:.2f}，包裝 {packaging}")


def main():
    stage = Usd.Stage.Open(str(ROOT / "main_store.usda"))
    snapshot(stage, "【行銷圖層開啟】促銷生效中：")
    for layer in stage.GetLayerStack():
        if layer.identifier.endswith("marketing_promo.usda"):
            stage.MuteLayer(layer.identifier)
    snapshot(stage, "【關閉 marketing_promo 圖層】自動恢復原狀：")
    print("→ 覆寫完全非破壞性：底層資產與陳列資料未被修改")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""切換貨架 Season_Layout 變體（Demo 用）。

執行：python scripts/switch_season.py Holiday_Sale
      python scripts/switch_season.py Normal_Day
切換後回 usdview 按 Ctrl+R 重載即可看到招牌顏色與促銷布條變化。
變體選擇寫入 store_layout.usda（空間設計部圖層），不動底層資產。
"""
import sys
from pathlib import Path

from pxr import Usd

ROOT = Path(__file__).resolve().parent.parent
SHELVES = ["/Store/Aisle_01/Shelf_A", "/Store/Aisle_01/Shelf_B", "/Store/Aisle_02/Shelf_C"]


def main():
    variant = sys.argv[1] if len(sys.argv) > 1 else "Holiday_Sale"
    if variant not in ("Normal_Day", "Holiday_Sale"):
        print("用法：python scripts/switch_season.py [Normal_Day|Holiday_Sale]")
        return 1
    stage = Usd.Stage.Open(str(ROOT / "main_store.usda"))
    layout = next(l for l in stage.GetLayerStack()
                  if l.identifier.endswith("store_layout.usda"))
    with Usd.EditContext(stage, layout):
        for path in SHELVES:
            prim = stage.GetPrimAtPath(path)
            prim.GetVariantSets().GetVariantSet("Season_Layout").SetVariantSelection(variant)
    layout.Save()
    print(f"✅ 三座貨架已切換為 {variant}，回 usdview 按 Ctrl+R 重載")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

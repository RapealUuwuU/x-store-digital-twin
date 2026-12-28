#!/usr/bin/env python3
"""產生簡報用圖表（SVG）與營運儀表板（HTML）。

執行：python scripts/make_charts.py（請先跑 sync_inventory.py）
產出：reports/chart_inventory_value.svg、reports/chart_hourly_stock.svg、
      reports/store_layout_diagram.svg、reports/dashboard.html
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parent.parent
REPORTS, DATA = ROOT / "reports", ROOT / "data"
for f in font_manager.findSystemFonts():
    if any(k in f for k in ("NotoSansCJK", "NotoSansTC", "wqy", "uming")):
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=f).get_name()
        break
plt.rcParams["axes.unicode_minus"] = False


def inventory_value_chart(rows):
    labels = [f"{r['sku']}\n{r['name']}" for r in rows]
    values = [float(r["subtotal"]) for r in rows]
    colors = ["#c0392b" if r["status"] != "上架" else "#2471a3" for r in rows]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.bar(labels, values, color=colors)
    ax.set_ylabel("架上價值（元）")
    ax.set_title("各 SKU 架上資產價值（紅色 = 缺貨隱藏）")
    for i, v in enumerate(values):
        ax.text(i, v + 12, f"${v:.0f}", ha="center", fontsize=9)
    ax.set_ylim(0, max(values) * 1.18)
    fig.tight_layout()
    fig.savefig(REPORTS / "chart_inventory_value.svg")
    plt.close(fig)


def hourly_chart(products):
    hourly = {}
    with open(DATA / "hourly_sales.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            hourly.setdefault(r["sku"], {})[int(r["hour"])] = int(r["stock"])
    fig, ax = plt.subplots(figsize=(10, 4.2))
    for p in products:
        series = hourly[p["sku"]]
        ax.plot(range(24), [series[h] for h in range(24)], marker="o", ms=3,
                label=f"{p['sku']} {p['name']}")
    ax.axvline(14, color="gray", ls="--", lw=1)
    ax.text(14.2, ax.get_ylim()[1] * 0.92, "14:00 補貨", color="gray", fontsize=9)
    ax.set_xlabel("時刻（TimeCode = 小時）")
    ax.set_ylabel("庫存量")
    ax.set_title("24 小時庫存變化（TimeSamples 模擬）")
    ax.legend(ncol=2, fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(REPORTS / "chart_hourly_stock.svg")
    plt.close(fig)


def layout_diagram(products):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.add_patch(Rectangle((-3.5, -2.0), 7.0, 4.5, facecolor="#eef2f5", edgecolor="#7f8c8d"))
    shelves = {"Shelf_A": (-1.7, -0.8, "貨架 A\n飲料"), "Shelf_B": (-0.2, -0.8, "貨架 B\n零食"),
               "Shelf_C": (1.6, -0.8, "貨架 C\n生鮮")}
    for x, z, label in shelves.values():
        ax.add_patch(FancyBboxPatch((x - 0.6, z - 0.25), 1.2, 0.5,
                                    boxstyle="round,pad=0.02", facecolor="#2471a3",
                                    edgecolor="none"))
        ax.text(x, z, label, ha="center", va="center", color="white", fontsize=10)
    ax.add_patch(FancyBboxPatch((2.4, 0.3), 1.0, 0.6, boxstyle="round,pad=0.02",
                                facecolor="#d4ac0d", edgecolor="none"))
    ax.text(2.9, 0.6, "促銷端架\n（Instancing）", ha="center", va="center", fontsize=10)
    for p in products:
        sx, sz, _ = shelves[p["shelf"]]
        ax.plot(sx + p["pos"][0], sz + 0.45, "o", color="#c0392b", ms=5)
        ax.annotate(p["sku"], (sx + p["pos"][0], sz + 0.45), fontsize=7,
                    ha="center", xytext=(0, 6), textcoords="offset points")
    ax.set_xlim(-3.7, 3.7)
    ax.set_ylim(-2.2, 2.7)
    ax.set_xlabel("X（公尺）")
    ax.set_ylabel("Z（公尺）")
    ax.set_title("X-Store 門市平面配置（俯視圖，紅點 = 商品貨位）")
    ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(REPORTS / "store_layout_diagram.svg")
    plt.close(fig)


def dashboard(rows, products):
    total_items = sum(int(r["stock"]) for r in rows if r["status"] == "上架")
    total_value = sum(float(r["subtotal"]) for r in rows)
    cards = "".join(
        f'<div class="card {"alert" if r["status"] != "上架" else ""}">'
        f"<h3>{r['sku']} {r['name']}</h3><p>庫存 {r['stock']}｜售價 ${float(r['price']):.2f}</p>"
        f"<p>小計 ${float(r['subtotal']):.2f}｜{r['status']}</p></div>" for r in rows)
    html = f"""<!DOCTYPE html>
<html lang="zh-TW"><head><meta charset="utf-8">
<title>X-Store 營運儀表板</title>
<style>body{{font-family:"Noto Sans TC",sans-serif;background:#0b132b;color:#e2e8f0;margin:24px}}
h1{{color:#38bdf8}}.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}}
.card{{background:#1c2541;border-radius:12px;padding:14px}}.alert{{border:2px solid #e74c3c}}
img{{max-width:100%;background:white;border-radius:12px;margin:12px 0}}</style></head>
<body><h1>X-Store Digital Twin 營運儀表板</h1>
<p>架上商品 {total_items} 件｜架上總價值 ${total_value:.2f}｜資料來源：POS 庫存同步（sync_inventory.py）</p>
<div class="grid">{cards}</div>
<img src="chart_inventory_value.svg" alt="各 SKU 架上價值">
<img src="chart_hourly_stock.svg" alt="24 小時庫存變化">
<img src="store_layout_diagram.svg" alt="門市平面配置">
</body></html>"""
    (REPORTS / "dashboard.html").write_text(html, encoding="utf-8")


def main():
    products = json.loads((DATA / "products.json").read_text(encoding="utf-8"))
    with open(REPORTS / "inventory_report.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    inventory_value_chart(rows)
    hourly_chart(products)
    layout_diagram(products)
    dashboard(rows, products)
    print("✅ 已產生 3 張 SVG 圖表與 reports/dashboard.html")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""建立 X-Store Digital Twin 基礎場景（資產庫 + 部門圖層 + 總裝場景）。

執行：python scripts/build_starter_scene.py
產出：assets/*.usda、layers/store_layout.usda、layers/merchandising.usda、
      layers/marketing_promo.usda、main_store.usda
      （layers/sim_timeseries.usda 與 layers/ops_alerts.usda 由 sync_inventory.py 產生，
        本腳本只在不存在時建立空圖層，確保 main_store.usda 隨時可開啟）
"""
import json
from pathlib import Path

from pxr import Gf, Kind, Sdf, Usd, UsdGeom, UsdLux, UsdShade

ROOT = Path(__file__).resolve().parent.parent
ASSETS, LAYERS, DATA = ROOT / "assets", ROOT / "layers", ROOT / "data"

RETAIL_ATTRS = [
    ("retail:sku", Sdf.ValueTypeNames.String, "BEV-000"),
    ("retail:price", Sdf.ValueTypeNames.Float, 0.0),
    ("retail:cost", Sdf.ValueTypeNames.Float, 0.0),
    ("retail:stock", Sdf.ValueTypeNames.Int, 0),
    ("retail:safety_stock", Sdf.ValueTypeNames.Int, 0),
    ("retail:expiry_date", Sdf.ValueTypeNames.String, "2027-12-31"),
    ("retail:supplier_id", Sdf.ValueTypeNames.String, "SUP-UNKNOWN"),
    ("retail:tax_rate", Sdf.ValueTypeNames.Float, 0.05),
]


def new_stage(path: Path, default_prim: str) -> Usd.Stage:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    stage.GetRootLayer().defaultPrim = default_prim
    return stage


def set_color(prim, rgb):
    UsdGeom.Gprim(prim).GetDisplayColorAttr().Set([Gf.Vec3f(*rgb)])


def cube(stage, path, size, pos, rgb):
    prim = UsdGeom.Cube.Define(stage, path)
    prim.GetSizeAttr().Set(1.0)
    prim.AddTranslateOp().Set(Gf.Vec3d(*pos))
    prim.AddScaleOp().Set(Gf.Vec3f(*size))
    set_color(prim.GetPrim(), rgb)
    return prim


def add_retail_attrs(prim, values=None):
    values = values or {}
    for name, type_name, default in RETAIL_ATTRS:
        prim.CreateAttribute(name, type_name).Set(values.get(name, default))


# ---------------------------------------------------------------- 資產庫
def build_base_schemas():
    stage = new_stage(ASSETS / "_base_schemas.usda", "_RetailProductBase")
    cls = stage.CreateClassPrim("/_RetailProductBase")
    add_retail_attrs(cls)
    cls.SetMetadata("comment", "商品共用商業規範（class）：所有商品資產以 inherits 繼承，"
                               "新增全域欄位只需改這一個檔案")
    stage.GetRootLayer().Save()


def build_materials():
    stage = new_stage(ASSETS / "materials.usda", "Materials")
    UsdGeom.Scope.Define(stage, "/Materials")
    specs = {
        "Mat_Normal": ((0.85, 0.85, 0.85), (0.0, 0.0, 0.0)),
        "Mat_Promo_Gold": ((0.95, 0.75, 0.10), (0.25, 0.18, 0.0)),
        "Mat_Alert_LowStock": ((0.90, 0.15, 0.10), (0.80, 0.10, 0.05)),
        "Mat_Alert_Expiring": ((0.95, 0.80, 0.10), (0.70, 0.55, 0.0)),
    }
    for name, (diffuse, emissive) in specs.items():
        mat = UsdShade.Material.Define(stage, f"/Materials/{name}")
        shader = UsdShade.Shader.Define(stage, f"/Materials/{name}/PreviewSurface")
        shader.CreateIdAttr("UsdPreviewSurface")
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*diffuse))
        shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emissive))
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(0.35)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    stage.GetRootLayer().Save()


def build_product(filename, root_name, shape, comment):
    stage = new_stage(ASSETS / filename, root_name)
    root = UsdGeom.Xform.Define(stage, f"/{root_name}")
    stage.SetDefaultPrim(root.GetPrim())
    Usd.ModelAPI(root.GetPrim()).SetKind(Kind.Tokens.component)
    root.GetPrim().GetInherits().AddInherit("/_RetailProductBase")
    root.GetPrim().SetMetadata("comment", comment)
    root.GetPrim().SetCustomDataByKey("department", "資產組")
    root.GetPrim().SetCustomDataByKey("supplier", "見 retail:supplier_id")

    if shape == "cylinder":      # 飲料罐：原點對齊底部
        body = UsdGeom.Cylinder.Define(stage, f"/{root_name}/Body")
        body.GetRadiusAttr().Set(0.11)
        body.GetHeightAttr().Set(0.34)
        body.GetAxisAttr().Set(UsdGeom.Tokens.y)  # 預設 Z 軸會讓罐子躺平
        body.AddTranslateOp().Set(Gf.Vec3d(0, 0.17, 0))
    elif shape == "cube":        # 零食包
        body = cube(stage, f"/{root_name}/Body", (0.24, 0.32, 0.10), (0, 0.16, 0), (0.1, 0.4, 0.9))
    else:                        # 生鮮盒
        body = cube(stage, f"/{root_name}/Body", (0.26, 0.22, 0.18), (0, 0.11, 0), (0.1, 0.4, 0.9))

    add_retail_attrs(root.GetPrim())

    vset = root.GetPrim().GetVariantSets().AddVariantSet("Packaging")
    for variant, rgb in [("Original_Blue", (0.10, 0.40, 0.90)),
                         ("Promo_Gold", (0.95, 0.75, 0.10))]:
        vset.AddVariant(variant)
        vset.SetVariantSelection(variant)
        with vset.GetVariantEditContext():
            set_color(body.GetPrim(), rgb)
    vset.SetVariantSelection("Original_Blue")
    stage.GetRootLayer().Save()


def build_shelf():
    stage = new_stage(ASSETS / "shelf_unit.usda", "ShelfUnit")
    root = UsdGeom.Xform.Define(stage, "/ShelfUnit")
    stage.SetDefaultPrim(root.GetPrim())
    Usd.ModelAPI(root.GetPrim()).SetKind(Kind.Tokens.assembly)
    root.GetPrim().SetMetadata("comment", "標準貨架 1.2m x 0.45m x 1.6m，原點在地板中心")
    metal = (0.25, 0.27, 0.30)
    for i, (x, z) in enumerate([(-0.58, -0.20), (0.58, -0.20), (-0.58, 0.20), (0.58, 0.20)]):
        cube(stage, f"/ShelfUnit/Post_{i}", (0.04, 1.6, 0.04), (x, 0.8, z), metal)
    for i, y in enumerate([0.10, 0.50, 0.90, 1.30]):
        cube(stage, f"/ShelfUnit/Board_{i}", (1.2, 0.04, 0.45), (0, y, 0), (0.45, 0.48, 0.52))
    cube(stage, "/ShelfUnit/BackPanel", (1.2, 1.6, 0.03), (0, 0.8, -0.21), (0.35, 0.38, 0.42))
    sign = cube(stage, "/ShelfUnit/Sign", (1.2, 0.22, 0.04), (0, 1.72, 0.10), (0.10, 0.35, 0.75))
    banner = cube(stage, "/ShelfUnit/PromoBanner", (1.0, 0.30, 0.02), (0, 1.05, 0.26),
                  (0.95, 0.75, 0.10))

    vset = root.GetPrim().GetVariantSets().AddVariantSet("Season_Layout")
    vset.AddVariant("Normal_Day")
    vset.SetVariantSelection("Normal_Day")
    with vset.GetVariantEditContext():
        set_color(sign.GetPrim(), (0.10, 0.35, 0.75))
        UsdGeom.Imageable(banner.GetPrim()).GetVisibilityAttr().Set(UsdGeom.Tokens.invisible)
    vset.AddVariant("Holiday_Sale")
    vset.SetVariantSelection("Holiday_Sale")
    with vset.GetVariantEditContext():
        set_color(sign.GetPrim(), (0.85, 0.15, 0.15))
        UsdGeom.Imageable(banner.GetPrim()).GetVisibilityAttr().Set(UsdGeom.Tokens.inherited)
    vset.SetVariantSelection("Normal_Day")
    stage.GetRootLayer().Save()


# ---------------------------------------------------------------- 部門圖層
SHELF_POS = {"Shelf_A": (-1.7, 0, -0.8), "Shelf_B": (-0.2, 0, -0.8), "Shelf_C": (1.6, 0, -0.8)}
ASSET_FILE = {"drink": "product_drink.usda", "snack": "product_snack.usda",
              "fresh": "product_fresh.usda"}


def slot_path(p):
    return f"/Store/{p['aisle']}/{p['shelf']}/Slot_{p['sku'].replace('-', '')}"


def build_store_layout():
    stage = new_stage(LAYERS / "store_layout.usda", "Store")
    store_prim = UsdGeom.Scope.Define(stage, "/Store")
    Usd.ModelAPI(store_prim.GetPrim()).SetKind(Kind.Tokens.group)
    cube(stage, "/Store/Floor", (7.0, 0.05, 5.0), (0, -0.025, 0), (0.55, 0.58, 0.62))
    cube(stage, "/Store/BackWall", (7.0, 3.0, 0.1), (0, 1.5, -2.0), (0.92, 0.93, 0.95))
    for aisle, x in [("Aisle_01", -0.95), ("Aisle_02", 1.6)]:
        aisle_prim = UsdGeom.Xform.Define(stage, f"/Store/{aisle}")
        Usd.ModelAPI(aisle_prim.GetPrim()).SetKind(Kind.Tokens.group)
        cube(stage, f"/Store/{aisle}/AisleSign", (1.6, 0.3, 0.05), (x, 2.3, -0.8),
             (0.05, 0.32, 0.52))
    for shelf, pos in SHELF_POS.items():
        aisle = "Aisle_02" if shelf == "Shelf_C" else "Aisle_01"
        prim = UsdGeom.Xform.Define(stage, f"/Store/{aisle}/{shelf}")
        prim.GetPrim().GetReferences().AddReference("../assets/shelf_unit.usda")
        prim.AddTranslateOp().Set(Gf.Vec3d(*pos))
    # 促銷端架（endcap）位置
    cube(stage, "/Store/PromoEndcap", (1.0, 0.9, 0.6), (2.9, 0.45, 0.6), (0.85, 0.60, 0.10))
    stage.GetRootLayer().Save()


def build_merchandising(products):
    stage = new_stage(LAYERS / "merchandising.usda", "Store")
    store_prim = UsdGeom.Scope.Define(stage, "/Store")
    Usd.ModelAPI(store_prim.GetPrim()).SetKind(Kind.Tokens.group)
    for p in products:
        # 父節點只用 over：若在此 def，會以空 xformOpOrder 蓋掉 store_layout 的貨架座標
        for parent in [f"/Store/{p['aisle']}", f"/Store/{p['aisle']}/{p['shelf']}"]:
            if not stage.GetPrimAtPath(parent).IsValid():
                stage.OverridePrim(parent)
        slot = UsdGeom.Xform.Define(stage, slot_path(p))
        slot.GetPrim().GetReferences().AddReference(f"../assets/{ASSET_FILE[p['asset']]}")
        slot.AddTranslateOp().Set(Gf.Vec3d(*p["pos"]))
        slot.AddScaleOp().Set(Gf.Vec3f(p["scale"], p["scale"], p["scale"]))
        add_retail_attrs(slot.GetPrim(), {
            "retail:sku": p["sku"], "retail:price": p["price"], "retail:cost": p["cost"],
            "retail:stock": p["stock"], "retail:safety_stock": p["safety_stock"],
            "retail:expiry_date": p["expiry_date"], "retail:supplier_id": p["supplier_id"],
        })
        slot.GetPrim().SetCustomDataByKey("product_name", p["name"])
        vset = slot.GetPrim().GetVariantSets().GetVariantSet("Packaging")
        if vset:
            vset.SetVariantSelection(p["packaging"])
    # 端架裝飾罐：Native Instancing 示範（同幾何重複排面共享原型）
    for i in range(12):
        can = UsdGeom.Xform.Define(stage, f"/Store/PromoEndcap_Can_{i:02d}")
        can.GetPrim().GetReferences().AddReference("../assets/product_drink.usda")
        can.GetPrim().SetInstanceable(True)
        can.AddTranslateOp().Set(Gf.Vec3d(2.55 + (i % 4) * 0.24, 0.90, 0.45 + (i // 4) * 0.18))
        can.AddScaleOp().Set(Gf.Vec3f(0.8, 0.8, 0.8))
    stage.GetRootLayer().Save()


def build_marketing_promo(products):
    """行銷圖層：只用 over 覆寫價格與包裝變體，絕不 def 幾何（非破壞性）。"""
    stage = new_stage(LAYERS / "marketing_promo.usda", "Store")
    rules = json.loads((DATA / "promo_rules.json").read_text(encoding="utf-8"))["rules"]
    by_sku = {p["sku"]: p for p in products}
    for rule in rules:
        p = by_sku[rule["sku"]]
        over = stage.OverridePrim(slot_path(p))
        over.CreateAttribute("retail:price", Sdf.ValueTypeNames.Float).Set(
            round(p["price"] * rule["discount_rate"], 2))
        vset = over.GetVariantSets().AddVariantSet("Packaging")
        vset.SetVariantSelection(rule["packaging"])
        over.SetCustomDataByKey("promo_note", rule["note"])
    stage.GetRootLayer().Save()


def ensure_empty_layer(name):
    path = LAYERS / name
    if not path.exists():
        stage = new_stage(path, "Store")
        store_prim = UsdGeom.Scope.Define(stage, "/Store")
        Usd.ModelAPI(store_prim.GetPrim()).SetKind(Kind.Tokens.group)
        stage.GetRootLayer().Save()


def build_main():
    stage = new_stage(ROOT / "main_store.usda", "Store")
    layer = stage.GetRootLayer()
    # subLayers 由強到弱：ops_alerts 最強（系統警示/缺貨），底層資產規範最弱
    layer.subLayerPaths = [
        "./layers/ops_alerts.usda",
        "./layers/marketing_promo.usda",
        "./layers/sim_timeseries.usda",
        "./layers/merchandising.usda",
        "./layers/store_layout.usda",
        "./assets/_base_schemas.usda",
    ]
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(23)
    stage.SetTimeCodesPerSecond(1)
    materials = UsdGeom.Scope.Define(stage, "/Materials")
    materials.GetPrim().GetReferences().AddReference("./assets/materials.usda")
    sun = UsdLux.DistantLight.Define(stage, "/Environment/SunLight")
    sun.GetIntensityAttr().Set(0.9)
    sun.AddRotateXYZOp().Set(Gf.Vec3f(-45, 30, 0))
    dome = UsdLux.DomeLight.Define(stage, "/Environment/DomeLight")
    dome.GetIntensityAttr().Set(0.15)
    stage.GetRootLayer().Save()


def main():
    products = json.loads((DATA / "products.json").read_text(encoding="utf-8"))
    build_base_schemas()
    build_materials()
    build_product("product_drink.usda", "DrinkAsset", "cylinder", "飲料罐資產 - 資產組建立")
    build_product("product_snack.usda", "SnackAsset", "cube", "零食包資產 - 資產組建立")
    build_product("product_fresh.usda", "FreshAsset", "box", "生鮮盒資產（含效期管理）- 資產組建立")
    build_shelf()
    build_store_layout()
    build_merchandising(products)
    build_marketing_promo(products)
    ensure_empty_layer("sim_timeseries.usda")
    ensure_empty_layer("ops_alerts.usda")
    build_main()
    print("✅ 基礎場景建置完成：assets/ + layers/ + main_store.usda")
    print("下一步：python scripts/sync_inventory.py（同步 POS 庫存並產生警示圖層與報表）")


if __name__ == "__main__":
    main()

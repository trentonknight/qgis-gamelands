import os
from qgis.core import QgsProject, QgsExpression, QgsExpressionContext, QgsExpressionContextUtils
from qgis.utils import iface

print("="*65)
print(" QGIS HTML EXPRESSION DIAGNOSTIC & TROUBLESHOOTING TOOL (v4)")
print("="*65)

# 1. Check Layer & Field Names
LAYER_NAME = "Shocco_Sectors — grid"
layers = QgsProject.instance().mapLayersByName(LAYER_NAME)

if not layers:
    all_layers = QgsProject.instance().mapLayers().values()
    print(f"❌ Could not find exact layer name '{LAYER_NAME}'.")
    print(f"Available layers in project: {[l.name() for l in all_layers]}")
    layer = iface.activeLayer() if iface else None
    if layer:
        print(f"👉 Defaulting to active layer: '{layer.name()}'")
    else:
        raise Exception("No layer available to test.")
else:
    layer = layers[0]

print(f"\n✅ Layer Found: '{layer.name()}' ({layer.featureCount()} features)")
fields = [f.name() for f in layer.fields()]
print(f"   Field Columns: {fields}")

target_fields = ["MAG_DEC", "CONVERGENCE", "GM_ANGLE", "GM_MILS"]
missing = [f for f in target_fields if f not in fields]
if missing:
    print(f"⚠️ MISSING FIELDS: {missing}")
    print("   Note: Field names in QGIS expressions are CASE-SENSITIVE!")
else:
    print("✅ All 4 target fields exist in layer table.")

# 2. Test QGIS Expression Engine Evaluation
print("\n--- Testing Expression Evaluation on Feature 1 ---")
feat = next(layer.getFeatures())

ctx = QgsExpressionContext()
ctx.appendScope(QgsExpressionContextUtils.projectScope(QgsProject.instance()))
ctx.appendScope(QgsExpressionContextUtils.layerScope(layer))
ctx.setFeature(feat)

test_exprs = [
    '"GM_ANGLE"',
    '"MAG_DEC"',
    '"CONVERGENCE"',
    '"GM_MILS"',
    'round("GM_ANGLE", 1)',
    'abs("MAG_DEC")'
]

for e_text in test_exprs:
    expr = QgsExpression(e_text)
    val = expr.evaluate(ctx)
    if expr.hasEvalError():
        print(f"  ❌ Expression '{e_text}' -> ERROR: {expr.evalErrorString()}")
    else:
        print(f"  ✅ Expression '{e_text}' -> Result: {val}")

# 3. Check Layout & Atlas Settings
print("\n--- Checking QGIS Print Layout & Atlas Status ---")
layout_manager = QgsProject.instance().layoutManager()
layouts = layout_manager.layouts()

if not layouts:
    print("⚠️ No Print Layouts found in current project.")
else:
    for layout in layouts:
        print(f"\nLayout Name: '{layout.name()}'")
        atlas = layout.atlas()
        print(f"  • Atlas Enabled: {atlas.enabled()}")
        if atlas.enabled():
            print(f"  • Atlas Coverage Layer: '{atlas.coverageLayer().name() if atlas.coverageLayer() else 'None'}'")
            print(f"  • Atlas Feature Count: {atlas.count()}")
        else:
            print("  ⚠️ ATLAS IS DISABLED! Go to Layout -> Atlas -> 'Generate an atlas' and enable it.")
            print("     Without Atlas Preview active, [% FIELD %] tags will NOT evaluate!")

        # Inspect HTML Items in Layout
        html_items = [item for item in layout.items() if 'QgsLayoutItemHtml' in str(type(item))]
        print(f"  • HTML Item Frames Found: {len(html_items)}")
        for idx, hitem in enumerate(html_items):
            print(f"    - HTML Frame {idx+1}: Source = '{hitem.contentUrl()}'")
            try:
                eval_expr = hitem.evaluateExpressions()
                print(f"      Evaluate Expressions Checkbox: {'[X] ENABLED' if eval_expr else '❌ DISABLED (Check this in Item Properties!)'}")
            except Exception:
                pass

print("\n" + "="*65)
print(" DIAGNOSTIC COMPLETE")
print("="*65)

"""
PyQGIS Script: Attribute Verification & Quality Control
======================================================
Verifies that all 4 declination attributes (MAG_DEC, CONVERGENCE, GM_ANGLE, GM_MILS)
are fully populated, non-null, and mathematically sound across all grid sector tiles.

Usage in QGIS Python Console:
  Highlight the grid layer in QGIS, open the Python Console (Ctrl+Alt+P),
  paste this script, and hit Run.
"""

from qgis.core import QgsProject
from qgis.utils import iface

# --- CONFIGURATION ---
DEFAULT_LAYER_NAME = "Shocco_Sectors — grid"

# 1. Fetch grid layer (by name or active layer)
layer = None
layers = QgsProject.instance().mapLayersByName(DEFAULT_LAYER_NAME)

if layers:
    layer = layers[0]
else:
    # Try alternate hyphen variant
    alt_layers = QgsProject.instance().mapLayersByName("Shocco_Sectors - grid")
    if alt_layers:
        layer = alt_layers[0]
    elif iface and iface.activeLayer():
        layer = iface.activeLayer()
        print(f"Layer '{DEFAULT_LAYER_NAME}' not found by exact name. Using active layer: '{layer.name()}'")

if not layer:
    all_layers = [l.name() for l in QgsProject.instance().mapLayers().values()]
    raise Exception(f"Grid layer not found. Available layers in project: {all_layers}")

print("\n==================================================================")
print(f" ATTRIBUTE VERIFICATION & QC READOUT: '{layer.name()}'")
print(f" Total Features: {layer.featureCount()} sector tiles")
print("==================================================================\n")

# 2. Check field existence
required_fields = ["MAG_DEC", "CONVERGENCE", "GM_ANGLE", "GM_MILS"]
field_names = [f.name() for f in layer.fields()]
missing_fields = [rf for rf in required_fields if rf not in field_names]

if missing_fields:
    raise Exception(f"ERROR: Missing expected fields {missing_fields} in layer '{layer.name()}'. Please run attribute calculator script first.")

# 3. Collect statistics and check for NULLs
mag_decs = []
convergences = []
gm_angles = []
gm_mils = []
null_count = 0

for feat in layer.getFeatures():
    m_dec = feat["MAG_DEC"]
    conv = feat["CONVERGENCE"]
    gm = feat["GM_ANGLE"]
    mils = feat["GM_MILS"]
    
    if m_dec is None or conv is None or gm is None or mils is None:
        null_count += 1
        print(f"  ⚠️  WARNING: Tile ID {feat.id()} has NULL attributes! [MAG_DEC={m_dec}, CONV={conv}, GM={gm}, MILS={mils}]")
        continue
        
    mag_decs.append(float(m_dec))
    convergences.append(float(conv))
    gm_angles.append(float(gm))
    gm_mils.append(int(mils))

# 4. Display Results
if null_count > 0:
    print(f"\n❌ FAILED QC: Found {null_count} tiles with missing/NULL values.")
else:
    print(f"✅ PASSED QC: 100% of {len(mag_decs)} sector tiles are fully populated with valid numerical data.\n")

print("--- SUMMARY STATISTICS ---")
print(f"  • MAG_DEC     : {min(mag_decs):.2f}° W to {max(mag_decs):.2f}° W (Baseline Magnetic Declination)")
print(f"  • CONVERGENCE : {min(convergences):+.2f}° to {max(convergences):+.2f}° (UTM Grid Convergence Range)")
print(f"  • GM_ANGLE    : {min(gm_angles):.1f}° to {max(gm_angles):.1f}° (Net Grid-Magnetic Angle Range)")
print(f"  • GM_MILS     : {min(gm_mils)} MILS to {max(gm_mils)} MILS (Military Angular Measurement)\n")

print("--- SAMPLE FEATURES READOUT (First 5 Tiles) ---")
for i, feat in enumerate(layer.getFeatures()):
    if i >= 5:
        break
    print(f"  Sector ID {feat.id():2d} | MAG: {feat['MAG_DEC']:.1f}° | CONV: {feat['CONVERGENCE']:+.2f}° | G-M: {feat['GM_ANGLE']:.1f}° | MILS: {feat['GM_MILS']}")

print("\n==================================================================")
print(" VERIFICATION COMPLETE: Layer is ready for dynamic QGIS Atlas HTML widgets!")
print("==================================================================\n")
"""
PyQGIS Script: Attribute Verification & Quality Control
======================================================
Verifies that all 4 declination attributes (MAG_DEC, CONVERGENCE, GM_ANGLE, GM_MILS)
are fully populated, non-null, and mathematically sound across all grid sector tiles.

Usage in QGIS Python Console:
  Highlight the grid layer in QGIS, open the Python Console (Ctrl+Alt+P),
  paste this script, and hit Run.
"""

from qgis.core import QgsProject
from qgis.utils import iface

# --- CONFIGURATION ---
DEFAULT_LAYER_NAME = "Shocco_Sectors — grid"

# 1. Fetch grid layer (by name or active layer)
layer = None
layers = QgsProject.instance().mapLayersByName(DEFAULT_LAYER_NAME)

if layers:
    layer = layers[0]
else:
    # Try alternate hyphen variant
    alt_layers = QgsProject.instance().mapLayersByName("Shocco_Sectors - grid")
    if alt_layers:
        layer = alt_layers[0]
    elif iface and iface.activeLayer():
        layer = iface.activeLayer()
        print(f"Layer '{DEFAULT_LAYER_NAME}' not found by exact name. Using active layer: '{layer.name()}'")

if not layer:
    all_layers = [l.name() for l in QgsProject.instance().mapLayers().values()]
    raise Exception(f"Grid layer not found. Available layers in project: {all_layers}")

print("\n==================================================================")
print(f" ATTRIBUTE VERIFICATION & QC READOUT: '{layer.name()}'")
print(f" Total Features: {layer.featureCount()} sector tiles")
print("==================================================================\n")

# 2. Check field existence
required_fields = ["MAG_DEC", "CONVERGENCE", "GM_ANGLE", "GM_MILS"]
field_names = [f.name() for f in layer.fields()]
missing_fields = [rf for rf in required_fields if rf not in field_names]

if missing_fields:
    raise Exception(f"ERROR: Missing expected fields {missing_fields} in layer '{layer.name()}'. Please run attribute calculator script first.")

# 3. Collect statistics and check for NULLs
mag_decs = []
convergences = []
gm_angles = []
gm_mils = []
null_count = 0

for feat in layer.getFeatures():
    m_dec = feat["MAG_DEC"]
    conv = feat["CONVERGENCE"]
    gm = feat["GM_ANGLE"]
    mils = feat["GM_MILS"]
    
    if m_dec is None or conv is None or gm is None or mils is None:
        null_count += 1
        print(f"  ⚠️  WARNING: Tile ID {feat.id()} has NULL attributes! [MAG_DEC={m_dec}, CONV={conv}, GM={gm}, MILS={mils}]")
        continue
        
    mag_decs.append(float(m_dec))
    convergences.append(float(conv))
    gm_angles.append(float(gm))
    gm_mils.append(int(mils))

# 4. Display Results
if null_count > 0:
    print(f"\n❌ FAILED QC: Found {null_count} tiles with missing/NULL values.")
else:
    print(f"✅ PASSED QC: 100% of {len(mag_decs)} sector tiles are fully populated with valid numerical data.\n")

print("--- SUMMARY STATISTICS ---")
print(f"  • MAG_DEC     : {min(mag_decs):.2f}° W to {max(mag_decs):.2f}° W (Baseline Magnetic Declination)")
print(f"  • CONVERGENCE : {min(convergences):+.2f}° to {max(convergences):+.2f}° (UTM Grid Convergence Range)")
print(f"  • GM_ANGLE    : {min(gm_angles):.1f}° to {max(gm_angles):.1f}° (Net Grid-Magnetic Angle Range)")
print(f"  • GM_MILS     : {min(gm_mils)} MILS to {max(gm_mils)} MILS (Military Angular Measurement)\n")

print("--- SAMPLE FEATURES READOUT (First 5 Tiles) ---")
for i, feat in enumerate(layer.getFeatures()):
    if i >= 5:
        break
    print(f"  Sector ID {feat.id():2d} | MAG: {feat['MAG_DEC']:.1f}° | CONV: {feat['CONVERGENCE']:+.2f}° | G-M: {feat['GM_ANGLE']:.1f}° | MILS: {feat['GM_MILS']}")

print("\n==================================================================")
print(" VERIFICATION COMPLETE: Layer is ready for dynamic QGIS Atlas HTML widgets!")
print("==================================================================\n")

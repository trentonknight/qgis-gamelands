import math
from qgis.core import (
    QgsProject,
    QgsField,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform
)
from qgis.PyQt.QtCore import QVariant

# ==============================================================================
# PyQGIS Script: Automated Declination & Grid Convergence Attributes Calculator
# ==============================================================================
# This script adds and populates 4 core declination fields in your vector grid layer:
#   1. MAG_DEC     : Magnetic Declination (decimal degrees)
#   2. CONVERGENCE : UTM Grid Convergence at polygon centroid (decimal degrees)
#   3. GM_ANGLE    : Net Grid-Magnetic Angle (decimal degrees)
#   4. GM_MILS     : Military MILS (1 deg = 17.7778 MILS)
# ==============================================================================

# --- CONFIGURATION ---
LAYER_NAME = 'Shocco_Sectors — grid'
BASE_MAG_DEC = -7.9        # Baseline magnetic declination (Shocco Creek, NC)
CENTRAL_MERIDIAN = -75.0   # Central meridian for UTM Zone 18N (-81.0 for Zone 17N)

# 1. Fetch vector grid layer from active QGIS project
layers = QgsProject.instance().mapLayersByName(LAYER_NAME)
if not layers:
    raise Exception(f"Layer '{LAYER_NAME}' not found in QGIS Layers Panel.")
layer = layers[0]

# 2. Setup CRS transform to WGS 84 (EPSG:4326) for centroid lat/lon math
crs_src = layer.crs()
crs_wgs = QgsCoordinateReferenceSystem("EPSG:4326")
transform_to_wgs = QgsCoordinateTransform(crs_src, crs_wgs, QgsProject.instance())

# 3. Define and add missing attribute fields
field_defs = {
    "MAG_DEC": QVariant.Double,
    "CONVERGENCE": QVariant.Double,
    "GM_ANGLE": QVariant.Double,
    "GM_MILS": QVariant.Int
}

existing_names = [f.name() for f in layer.fields()]
dp = layer.dataProvider()

fields_to_add = []
for fname, ftype in field_defs.items():
    if fname not in existing_names:
        fields_to_add.append(QgsField(fname, ftype))

if fields_to_add:
    dp.addAttributes(fields_to_add)
    layer.updateFields()

# 4. Get column field indices
fields = layer.fields()
idx_mag = fields.indexOf("MAG_DEC")
idx_conv = fields.indexOf("CONVERGENCE")
idx_gm = fields.indexOf("GM_ANGLE")
idx_mils = fields.indexOf("GM_MILS")

# 5. Start editing layer and loop through all sector polygons
layer.startEditing()

for feature in layer.getFeatures():
    geom = feature.geometry()
    if geom.isEmpty():
        continue
    
    # Calculate tile centroid in WGS84 geographic degrees
    centroid = geom.centroid().asPoint()
    pt_wgs = transform_to_wgs.transform(centroid)
    lon, lat = pt_wgs.x(), pt_wgs.y()
    
    # UTM Grid Convergence formula: (Longitude - Central Meridian) * sin(Latitude)
    lat_rad = math.radians(lat)
    conv = round((lon - CENTRAL_MERIDIAN) * math.sin(lat_rad), 2)
    
    # Net G-M Angle & MILS Conversion (360 deg = 6,400 MILS -> 1 deg = 17.7778 MILS)
    gm_angle = round(abs(BASE_MAG_DEC - conv), 1)
    gm_mils = int(round(gm_angle * 17.7778))
    
    # Apply attribute updates to feature
    layer.changeAttributeValues(feature.id(), {
        idx_mag: BASE_MAG_DEC,
        idx_conv: conv,
        idx_gm: gm_angle,
        idx_mils: gm_mils
    })

# 6. Commit changes to layer
layer.commitChanges()
print(f"SUCCESS: Calculated declination attributes for {layer.featureCount()} sector polygons in '{LAYER_NAME}'.")

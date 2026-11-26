# NC Game Land MGRS Tactical Mapbook Kit

This repository provides a standardized QGIS project template and print layout framework for producing 1:24,000 scale, 1,000-meter MGRS (Military Grid Reference System) multi-page atlas map books for North Carolina Game Lands.

The workflow integrates official NC Wildlife Resources Commission (NCWRC) boundary data with USGS Topographic basemaps, formatted specifically for field navigation using a lensatic/baseplate compass and standard GTA 5-2-12 coordinate scales.

---

## Repository Files & Assets

| File / Folder | Type | Description |
| :--- | :--- | :--- |
| `NC_GameLand_Master_Project.qgz` | QGIS Project File | Master QGIS project file pre-configured with coordinate reference systems (UTM Zone 18N / EPSG:32618), default layer groupings, and USGS Topo XYZ/WMTS basemap connections. |
| `NC_GameLand_Master_Project.qpt` | QGIS Print Layout Template | 8.5" × 11" landscape layout template containing the 1:24,000 map frame, 1,000m MGRS coordinate grid styling, scale bars, margin annotations, and sidebar panel bindings. |
| `assets/` | Asset Directory | Folder holding graphic vector/raster assets used in the layout sidebar (e.g., SVG borders, declination graphics, logo panels). |
| `assets/usgs_sidebar_panel_v3.png` | Sidebar Asset | High-visibility vertical sidebar panel containing the 3-arm declination diagram (8.5° W G-M Angle), field conversion rules, dual scale bars, and MGRS scope box. |
| `assets/usgs_declination_diagram_v2.png` | Declination Graphic | Standalone high-contrast G-M Angle diagram displaying True North (TN), Grid North (GN), and Magnetic North (MN). |
| `assets/usgs_layout_backdrop_frame.svg` | Layout Vector Frame | Clean vector outline frame for map sheet borders and sidebar panels. |

---

## Prerequisites & Data Sources

1. **Software:** QGIS 3.x (Open Source Geographic Information System).
2. **Game Land Boundaries:** Download `GameLands.kmz` from the official North Carolina Wildlife Resources Commission (NCWRC) portal or state GIS open data hubs.
3. **Basemap Data:** Streaming USGS Topographic Map Service (`USGSTopo` XYZ Tile URL or WMS/WMTS service) or OpenStreetMap.
4. **Field Tools:** Physical GTA 5-2-12 Coordinate Scale and Protractor (1:24,000 scale) and magnetic compass.

---

## Walkthrough: Mapping a New NC Game Land

Follow this 5-minute step-by-step workflow to generate a complete multi-page tactical map book for any game land in North Carolina.

### Step 1: Launch Master Project & Load Game Land Data
1. Open `NC_GameLand_Master_Project.qgz` in QGIS.
2. Drag and drop your downloaded `GameLands.kmz` (or specific game land vector file) into the **Layers Panel**.
3. In the Layers Panel, ensure your layer hierarchy is ordered as follows:
   - **Top Layer:** Game Land Boundary / Points of Interest
   - **Middle Layer:** Atlas Coverage Sector Grid (created in Step 3)
   - **Bottom Layer:** `USGS Topo` Basemap Tile Stream

### Step 2: Configure Layer Symbology
1. Right-click the newly loaded Game Land layer → **Properties → Symbology**.
2. Set the **Fill Style** to **No Brush / Transparent Fill** (allowing underlying elevation contours, roads, and hydrography to remain visible).
3. Set the **Stroke / Outline** to a high-visibility color (e.g., Bright Red `#FF0000` or Orange) with a line weight of **`0.6 mm`**.

### Step 3: Generate the Atlas Sector Grid
Because each game land covers a different geographic location, you generate a 4,800m × 4,800m sector grid to drive page generation:
1. In the main menu, navigate to **Vector → Research Tools → Create Grid...**
2. Set the parameters:
   - **Grid Type:** `Rectangle (Polygon)`
   - **Grid Extent:** Click `...` → **Calculate from Layer** → Select your Game Land boundary layer.
   - **Horizontal Spacing:** `4800` (meters)
   - **Vertical Spacing:** `4800` (meters)
   - **Grid CRS:** `EPSG:32618 - WGS 84 / UTM Zone 18N` (or Zone 17N for Western NC)
3. Click **Run**. A new layer named `Grid` will appear in your Layers Panel.
4. Set the `Grid` layer symbology fill and outline to **No Pen / Transparent** so grid boundaries do not obstruct map reading.

### Step 4: Open Print Layout & Bind Atlas
1. Navigate to **Project → Layout Manager** (or **Layouts → NC_GameLand_Master_Project**).
2. If opening in a fresh project, go to **Layout → Add Items / Load Template** and choose `NC_GameLand_Master_Project.qpt`.
3. In the right-hand panel, select the **Atlas** tab:
   - Check **Generate an atlas**.
   - Set **Coverage layer** to your newly generated `Grid` polygon layer.
   - Set **Page name** to `id` or grid feature attribute.
4. Click on the main map canvas (**Map 1**):
   - In **Item Properties**, verify **Controlled by atlas** is checked.
   - Set scale mode to **Fixed scale** at `24000` (1:24,000 scale).

### Step 5: Verify MGRS Grid Lines & Sidebar Assets
1. Select **Map 1 → Item Properties → Grids → Modify Grid...**:
   - Verify Grid Spacing is set to `1000m` (Horizontal and Vertical).
   - Ensure Grid Type is set to **Solid** with a fine line weight (`0.2 mm`, 50% opacity gray).
   - Confirm Coordinate Annotations are displayed along grid margins.
2. Verify that the right sidebar image element points to `assets/usgs_sidebar_panel_v3.png`.

### Step 6: Export the Final Map Book PDF
1. Click the **Preview Atlas** toolbar button to cycle through individual sector sheets and confirm coverage.
2. Go to the top layout menu: **Atlas → Export Atlas as PDF...**
3. Choose a destination folder (e.g., `Shocco_Creek_MGRS_MapBook.pdf`).

---

## Field Use & Protractor Calibration (GTA 5-2-12)

### Printing Guidelines
- Always print generated PDF files at **Actual Size** or **100% Scale**.
- **DO NOT** select "Fit to Printable Area", "Shrink to Fit", or "Scale to Page", as paper scaling invalidates distance measurements and protractor coordinate reading.

### Physical Calibration Test
Before taking maps into the field, place the **1:24,000 scale** corner of your plastic **GTA 5-2-12 coordinate scale** directly over any 1,000m grid square on the printed sheet. The 0-to-1,000m ruler ticks on the protractor must align exactly with the printed grid lines.

### Declination & Bearing Conversions (8.5° W G-M Angle)
Refer to the sidebar panel (`usgs_sidebar_panel_v3.png`) on your printed map sheet when converting bearings:
- **Plotting Map Azimuth to Compass Bearing (Map ➔ Compass):** **ADD 8.5°** to your measured Grid Azimuth.
- **Plotting Compass Bearing to Map Grid (Compass ➔ Map):** **SUBTRACT 8.5°** from your field magnetic reading.

---

## UTM Zone Reference for North Carolina

North Carolina spans across two UTM Projection Zones:
- **UTM Zone 18N (EPSG:32618):** Covers Central and Eastern North Carolina (e.g., Shocco Creek, Uwharrie, Holly Shelter, Croatan). *Default in master template.*
- **UTM Zone 17N (EPSG:32617):** Covers Western North Carolina mountains (e.g., Pisgah, Nantahala, South Mountains).

When mapping game lands in Western NC, update the project CRS to `EPSG:32617` and set the Grid CRS in Step 3 to Zone 17N.

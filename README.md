# MGRS Topographic Atlas Builder (NC & Maine Game Lands)

A standardized, modular workflow for generating **Military Grid Reference System (MGRS)** tactical topographic map books and hunting atlas series in QGIS for **North Carolina Game Lands**, **Maine Wildlife Management Districts (WMDs)**, and custom public land boundaries.

This repository provides reusable assets—including modular HTML collar widgets, scale converters, declination cards, and layout templates—to quickly spin up a self-contained QGIS Atlas for any new location.

---

## 📁 Repository Structure

```text
qgis-gamelands/
├── atlas/
│   └── <location_slug>/         # QGIS project files per area (e.g., shocco_creek/, maine_wmd_1/)
│       └── <location_name>.qgz
├── data/                        # Raw & processed vector layers (.kmz, .gpkg, .geojson)
│   ├── GameLands.kmz
│   ├── GameLands_AccessPoints.kmz
│   ├── GameLands_Roads_Trails.kmz
│   └── BearManagementAreas.kmz
├── projects/                    # Exported project snapshots
├── templates/                   # Exported QGIS Print Layout templates (.qpt)
│   └── tactical_mgrs_atlas.qpt
└── widgets/                     # Dynamic HTML collar and sidebar cards
    ├── bottom_bar.html
    ├── conversions.html
    ├── declination.html
    ├── mgrs.html
    └── terrain.html
```

> **Important**: Always verify that **Project Properties ➔ General ➔ Save paths** is set to **`Relative`**. This ensures project files (`.qgz`), vector data (`data/`), and HTML widgets (`widgets/`) resolve automatically across any operating system.

---

## 🧭 Walkthrough: Setting Up a New Location (NC or Maine)

Follow these steps to build a 1,000 m × 1,000 m MGRS tactical sector atlas from scratch for any new game land or wildlife management area.

---

### Step 1: Load & Extract Target Property Boundary

1. Open QGIS and drag the state vector dataset from `./data/` into your canvas (e.g., `GameLands.kmz` for NC or your Maine WMD boundary dataset).
2. Open the attribute table or use **Select Features by Expression** (`Ctrl+F` / `Cmd+F`):
   * **For NC Game Lands**: `"G_NAME" LIKE '%Target_Name%'` (e.g. `Shocco Creek`, `Uwharrie`, `Green River`).
   * **For Maine WMDs**: `"WMD" = 'District_Number'` or `"NAME" LIKE '%Target_WMD%'`.
3. Right-click the layer ➔ **Export ➔ Save Selected Features As...**
   * **Format**: GeoPackage or Shapefile / GeoJSON.
   * **Filename**: `./data/<location_name>_boundary.gpkg`.
   * **CRS**: Use your local UTM Zone (e.g., `EPSG:32617` / UTM 17N for western NC, `EPSG:32618` / UTM 18N for eastern NC/Maine).

---

### Step 2: Create the 1,000 m × 1,000 m Fishnet Grid

1. Open **Vector ➔ Research Tools ➔ Create Grid**.
2. Configure parameters:
   * **Grid type**: `Rectangle (Polygon)`
   * **Grid extent**: Click `...` ➔ **Calculate from Layer** ➔ Select `<location_name>_boundary`.
   * **Horizontal spacing**: `1000 meters` (`1000.0`)
   * **Vertical spacing**: `1000 meters` (`1000.0`)
   * **Grid CRS**: Select the active projected UTM CRS (`EPSG:32617` or `EPSG:32618`).
3. Click **Run**. QGIS generates a full 1 km × 1 km fishnet grid over the bounding extent.

---

### Step 3: Extract Active Sector Sheets (`Extract by Location`)

1. Open **Vector ➔ Geoprocessing Tools ➔ Extract by Location**.
2. Set parameters:
   * **Extract features from**: `Grid` (the 1,000 m × 1,000 m layer created in Step 2).
   * **Where the features (spatial predicate)**: Check **`intersects`**.
   * **By comparing to the features from**: `<location_name>_boundary`.
3. Click **Run**.
4. Save the resulting layer as **`<location_name>_sectors`** inside `./data/`.

---

### Step 4: Populate Sector Attributes for HTML Cards

Open the attribute table of **`<location_name>_sectors`**, enable editing (`Ctrl+E` / `Cmd+E`), and add these fields via **Field Calculator** (`Ctrl+I` / `Cmd+I`):

| Field Name | Type | Value / Expression Example | Used By Widget |
| :--- | :--- | :--- | :--- |
| `GAMELAND_NAME` | Text (String) | `'Shocco Creek Game Land'` or `'Maine WMD 15'` | `bottom_bar.html` |
| `GRID_ZONE` | Text (String) | `'18S'` (or your local MGRS Grid Zone Designator) | `mgrs.html` |
| `DECLINATION` | Real / Text | `-8.5` (or local magnetic declination) | `declination.html` |

Save layer edits and turn off editing.

---

### Step 5: Configure QGIS Atlas

1. Open **Project ➔ New Print Layout** (or load `./templates/tactical_mgrs_atlas.qpt`).
2. Open the **Atlas** panel on the right:
   * Check **Generate an atlas**.
   * **Coverage layer**: Select `<location_name>_sectors`.
   * **Page name**: Set to `[% @atlas_featurenumber %]`.
   * **Filter by**: Optional (e.g. `"GAMELAND_NAME" IS NOT NULL`).
3. Select the Map Item on the canvas:
   * Under **Item Properties**, check **Controlled by Atlas**.
   * Set **Margin around feature**: `10%` (or fixed scale such as `1:24,000`).
   * Under **Grids**, add an MGRS Grid set to **`1000.0 meters`** interval with **Solid** lines and **Zebra** border frame.

---

### Step 6: Embed Bottom & Sidebar HTML Collar Widgets

To attach dynamic metadata cards to your layout:

1. Click **Layout ➔ Add HTML** and draw a frame across the bottom margin (height ~35 mm to 50 mm).
2. Under **Item Properties ➔ HTML Frame**:
   * **URL**: Set relative path to the desired widget, e.g., `../../widgets/bottom_bar.html`.
   * Check **Evaluate QGIS expressions inside HTML code (`[% ... %]`)**.
3. Repeat for modular sidebar/bottom cards:
   * `./widgets/declination.html` (Magnetic vs Grid Declination diagram)
   * `./widgets/mgrs.html` (MGRS 1,000 m coordinate reading specs)
   * `./widgets/conversions.html` (Land-nav distance unit conversions)
   * `./widgets/terrain.html` (Elevation & terrain profile summary)
4. Set frame properties: **Background = Unchecked (Transparent)**, **Scrollbars = Disabled**.

---

## 💾 Saving & Exporting

1. Save project as `./atlas/<location_name>/<location_name>.qgz` (or `.qgs`).
2. Export your layout template to `./templates/<location_name>.qpt` for instant reuse on future game lands.
3. Commit your workspace to Git:
   ```bash
   git add .
   git commit -m "Add new atlas project for <Location Name>"
   git push origin main
   ```


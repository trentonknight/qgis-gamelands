# MGRS Topographic Atlas Builder (NC & Maine Game Lands)

A standardized, modular workflow for generating **Military Grid Reference System (MGRS)** tactical topographic map books and hunting atlas series in QGIS for **North Carolina Game Lands**, **Maine Wildlife Management Districts (WMDs)**, and custom public land boundaries.

This repository provides reusable assets—including modular HTML collar widgets, master CSS stylesheets, scale converters, declination cards, and a **pure-Python CLI automation pipeline** powered by `uv` and `qgis_process` to instantly generate sector grids and batch-export atlas mapbooks.

---

## Repository Structure

```text
qgis-gamelands/
├── atlas/                       # QGIS project files per area (e.g., shocco_creek/, maine_wmd_1/)
│   └── shocco_creek/
│       └── Shocco_Creek.qgz
├── automation/                  # Standalone Python automation environment
│   ├── pyproject.toml           # Tool dependencies (geopandas, shapely, pyproj, mgrs)
│   ├── uv.lock                  # Deterministic lockfile
│   └── step1_generate_grid.py   # Headless grid & attribute generator
├── data/                        # Vector layers (.kmz, .gpkg, .geojson)
│   ├── GameLands.kmz            # NC state boundary polygons (90+ KMZ sub-layers)
│   ├── GameLands_AccessPoints.kmz
│   ├── GameLands_Roads_Trails.kmz
│   ├── BearManagementAreas.kmz
│   └── shocco_creek_mgrs_grid.gpkg  # Generated 1,000m sector grid
├── map_examples/                # Exported sample map renderings (.png)
├── projects/                    # Project backup snapshots (.qgz / .qgs)
├── scripts/                     # Auxiliary utility scripts
├── templates/                   # QGIS Print Layout templates (.qpt)
│   └── shocco_creek.qpt
└── widgets/                     # Dynamic HTML collar and sidebar cards
    ├── olive_theme.css          # Master stylesheet for sidebar cards & bottom collar
    ├── bottom_bar.html          # Full-width collar bar (Layout name, Quad, Scale, MGRS)
    ├── conversions.html         # Land navigation unit conversion card
    ├── declination.html         # True / Magnetic / Grid North declination card
    ├── mgrs.html                # MGRS 1,000m coordinate reading guide
    └── terrain.html             # Terrain profile, slope & emergency distress card
```

> **Important Path Rule**: Always verify that **Project Properties ➔ General ➔ Save paths** is set to **`Relative`**. This ensures project files (`.qgz`), vector data (`data/`), and HTML widgets (`widgets/`) resolve automatically across any OS.

---

## 🐍 Automated Python Toolchain (`uv` + `qgis_process`)

To bypass manual grid creation and avoid macOS PyQGIS GUI crashes, the workflow uses a two-step headless pipeline:

### Step 1: Headless Grid & Attribute Generator (`step1_generate_grid.py`)

Runs in pure Python (no QGIS GUI required) using `uv` for dependency management:

1. **Environment Setup**:
   ```bash
   cd ./automation
   uv sync
   ```
   *`uv sync` reads `pyproject.toml` (`package = false`), creates `.venv`, and locks dependencies (`geopandas`, `shapely`, `pyproj`, `numpy`, `mgrs`) in milliseconds without requiring a `requirements.txt` file.*

2. **Run Grid Generation**:
   ```bash
   uv run python step1_generate_grid.py \
     --boundary "../data/GameLands.kmz" \
     --name "Shocco Creek" \
     --output "../data/shocco_creek_mgrs_grid.gpkg"
   ```

3. **What Step 1 Performs Automatically**:
   * **Multi-Layer KMZ Parsing**: Iterates through all sub-layers in `GameLands.kmz` to find target property polygons by matching layer names and KML balloon text.
   * **UTM Projection Auto-Detection**: Reprojects the property boundary to its optimal local UTM coordinate reference system (`EPSG:32617` or `EPSG:32618`).
   * **Buffered 1,000 m Fishnet Grid**: Generates a 1 km × 1 km grid with a 500 m spatial buffer to prevent clipped boundary tiles.
   * **Geomagnetic & MGRS Enrichment**: Computes and populates feature attributes for Grid Zone Designation (`GRID_ZONE`), 100k Square ID (`MGRS_100K`), Magnetic Declination (`MAG_DEC`), Grid Convergence (`CONVERGENCE`), Net G-M Angle (`GM_ANGLE`), and MILS (`GM_MILS`).

---

### Step 2: Headless Atlas Batch Export (`qgis_process`)

To export multi-page PDF mapbooks safely on macOS without Qt/Cocoa GUI crashes, execute QGIS's native command-line tool:

```bash
/Applications/QGIS.app/Contents/MacOS/qgis_process run native:atlasexport \
  -- INPUT="../atlas/shocco_creek/Shocco_Creek.qgz" \
  -- LAYOUT="MGRS Tactical Layout 50mm" \
  -- OUTPUT="../data/Shocco_Creek_Atlas.pdf"
```

---

## 🧭 Manual Setup Walkthrough (QGIS GUI)

For manual project building or layout editing in the QGIS interface:

### Step 1: Ingest Boundary & Create Sector Grid
1. Drag vector datasets from `./data/` into QGIS.
2. Filter the target property using **Select Features by Expression** (e.g. `"G_NAME" LIKE '%Shocco Creek%'`).
3. Run **Vector ➔ Research Tools ➔ Create Grid** (Rectangle/Polygon, 1,000 m spacing in local UTM CRS).
4. Run **Vector ➔ Geoprocessing Tools ➔ Extract by Location** (`intersects` target boundary) to save `<location_name>_sectors.gpkg`.

### Step 2: Configure QGIS Atlas & Map Item
1. Open **Project ➔ New Print Layout** (or load `templates/shocco_creek.qpt`).
2. In the **Atlas** panel:
   * Check **Generate an atlas**.
   * Set **Coverage layer** to `<location_name>_sectors`.
   * Set **Page name** to `[% @atlas_featurenumber %]`.
3. In Map Item Properties:
   * Check **Controlled by Atlas** (Margin: `10%` or fixed scale `1:24,000`).
   * Under **Grids**, add an MGRS Grid set to `1000.0 meters` interval with Zebra frame.

### Step 3: Embed HTML Collar & Sidebar Widgets
1. Add HTML Frames to the layout referencing relative widget paths:
   * `../../widgets/bottom_bar.html` (Full collar header, quad name, scale, and MGRS badges)
   * `../../widgets/declination.html` (True / Magnetic / Grid North diagram)
   * `../../widgets/mgrs.html` (1,000 m coordinate reading rules)
   * `../../widgets/conversions.html` & `../../widgets/terrain.html` (Navigation & terrain cards)
2. Check **Evaluate QGIS expressions inside HTML code (`[% ... %]`)**.
3. Set frame background to transparent and disable scrollbars. All widgets reference `olive_theme.css` for consistent styling.

---

## 📑 Generated Sector Attribute Schema & QGIS Expressions

The pipeline populates the grid GeoPackage with attributes consumed directly by the HTML widgets:

| Attribute Name | Data Type | Description / QGIS Expression | HTML Widget Usage |
| :--- | :--- | :--- | :--- |
| `GAMELAND_NAME` | String | Property name (e.g., `'Shocco Creek Game Land'`) | `bottom_bar.html` |
| `QUAD_NAME` | String | USGS 7.5-minute quadrangle designation | `bottom_bar.html` |
| `GRID_ZONE` | String | MGRS Grid Zone Designation (e.g., `'18S'`) | `bottom_bar.html`, `mgrs.html` |
| `MGRS_100K` | String | MGRS 100,000 m Square Identifier (e.g., `'UJ'`) | `bottom_bar.html`, `mgrs.html` |
| `MAG_DEC` | Real | Local magnetic declination angle in degrees | `declination.html` |
| `CONVERGENCE` | Real | Calculated grid convergence angle in degrees | `declination.html` |
| `GM_ANGLE` | Real | Net Grid-to-Magnetic angle (`abs(MAG_DEC) - CONVERGENCE`) | `declination.html` |
| `GM_MILS` | Integer | Net G-M angle converted to angular mils | `declination.html` |
| `AGENCY` | String | Managing state wildlife agency | `bottom_bar.html` |

---

## 💡 Lessons Learned & Troubleshooting Guide

### 1. macOS QGIS File Dialog Crash Bug
* **Issue**: macOS native file chooser dialogs can pass signal events that crash or close QGIS windows.
* **Fix**: Drag files directly from the QGIS Browser Panel or run headless via `qgis_process`.

### 2. Multi-Layer KMZ Feature Extraction
* **Issue**: State datasets like `GameLands.kmz` store features across 90+ separate KML sub-layers, causing default readers to return empty tables.
* **Fix**: Use `step1_generate_grid.py`, which scans all sub-layer names and HTML balloon descriptions to extract boundary geometries automatically.

### 3. Master CSS Styling Across HTML Widgets
* **Issue**: Removing inline CSS styles from individual widget files can result in unstyled HTML elements if the shared stylesheet is missing key classes.
* **Fix**: `olive_theme.css` houses container classes for both vertical sidebar cards (`.card`, `.grid-row`) and horizontal collar bars (`.collar-card`, `.col-left`, `.col-center`, `.col-right`).

---

## 🚀 Version Control Commands

```bash
git add .
git commit -m "Update automation workflow, pyproject.toml setup, and master theme widgets"
git push origin main
```


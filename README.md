# MGRS Tactical Topographic Atlas Builder

A standardized, modular workflow for generating **Military Grid Reference System (MGRS)** tactical topographic map books and hunting atlas series in QGIS for state game lands, Wildlife Management Districts (WMDs), national forests, and custom public land boundaries.

This repository provides reusable assets—including modular HTML collar widgets, master CSS stylesheets, scale converters, declination cards, and a **pure-Python CLI automation pipeline** powered by `uv` and `qgis_process` to inspect property layers, generate sector grids, and batch-export atlas mapbooks.

---

## Repository Structure

```text
qgis-gamelands/
├── .gitignore                   # Ignores .venv, system files, lockfiles, and PDF exports
├── atlas/                       # QGIS project files (e.g., Master_Mapbooks.qgz)
│   └── Master_Mapbooks.qgz
├── automation/                  # Standalone Python automation environment
│   ├── pyproject.toml           # Tool dependencies (geopandas, shapely, pyproj, mgrs, pyogrio)
│   ├── uv.lock                  # Deterministic environment lockfile
│   ├── list_gamelands.py        # Utility script to inspect boundary layers and property names
│   └── step1_generate_grid.py   # Headless grid & dynamic attribute generator
├── data/                        # Vector boundaries and generated sector grids (.kmz, .gpkg, .geojson)
│   ├── GameLands.kmz            # Boundary dataset (90+ property KML sub-layers)
│   ├── GameLands_AccessPoints.kmz
│   ├── GameLands_Roads_Trails.kmz
│   ├── jordan_mgrs_grid.gpkg    # Generated 1,000m sector grid for Jordan
│   └── uwharrie_national_forest_mgrs_grid.gpkg
├── map_examples/                # Sample map exports and rendered collar cards (.png)
├── projects/                    # Project backup snapshots (.qgz / .qgs)
├── scripts/                     # Auxiliary utility scripts
├── templates/                   # Exported QGIS Print Layout templates (.qpt)
└── widgets/                     # Dynamic HTML collar and sidebar cards
    ├── olive_theme.css          # Master stylesheet for sidebar cards & bottom collar
    ├── bottom_bar.html          # Full-width collar bar (Layout name, Quad/Series, Scale, MGRS)
    ├── conversions.html         # Land navigation unit conversion card
    ├── declination.html         # True / Magnetic / Grid North declination card
    ├── mgrs.html                # MGRS 1,000m coordinate reading guide
    └── terrain.html             # Terrain profile, slope & emergency distress card
```

> **Important Path Rule**: Always verify that **Project Properties ➔ General ➔ Save paths** is set to **`Relative`**. This ensures project files (`.qgz`), vector data (`data/`), and HTML widgets (`widgets/`) resolve automatically across any machine or environment.

---

## 🐍 Automated Python Toolchain (`uv` + `qgis_process`)

The automated pipeline bypasses manual grid construction and avoids macOS PyQGIS GUI crashes through a modular headless workflow:

### Step 0: Inspect Property Names (`list_gamelands.py`)

Inspect multi-layer KML/KMZ archives, Shapefiles, or GeoJSON boundaries to view exact property names before grid generation:

```bash
cd ./automation

# 1. List all available property names and layer counts
uv run python list_gamelands.py

# 2. Search for a specific property name (case-insensitive)
uv run python list_gamelands.py --search "Jordan"
```

### Step 1: Headless Grid & Attribute Generator (`step1_generate_grid.py`)

Generates an isolated 1,000m MGRS grid clipped to the target boundary and populates dynamic layout attributes:

```bash
# Basic Usage (automatically outputs to ../data/<slug>_mgrs_grid.gpkg)
uv run python step1_generate_grid.py --name "Jordan"

# Custom Map Series / Quad Title (optional)
uv run python step1_generate_grid.py --name "Uwharrie National Forest" --quad "UWHARRIE 7.5"
```

#### What Step 1 Performs Automatically:
* **Multi-Layer KMZ Parsing**: Automatically matches target names against multi-layer KML/KMZ archives without requiring manual extraction.
* **UTM Projection Auto-Detection**: Reprojects the property boundary to its optimal local UTM Coordinate Reference System (e.g., `EPSG:32617` or `EPSG:32618`).
* **Buffered 1,000 m Fishnet Grid**: Generates a 1 km × 1 km grid with a 500 m spatial buffer to prevent clipped boundary tiles.
* **Geomagnetic & MGRS Enrichment**: Calculates feature attributes for Grid Zone Designation (`GRID_ZONE`), 100k Square ID (`MGRS_100K`), Magnetic Declination (`MAG_DEC`), Grid Convergence (`CONVERGENCE`), Net G-M Angle (`GM_ANGLE`), and MILS (`GM_MILS`).
* **Dynamic Output Filenames**: Automatically derives output paths like `../data/jordan_mgrs_grid.gpkg` to prevent accidental overwrites.

---

### Step 2: Headless Atlas Batch Export (`qgis_process`)

To export multi-page PDF mapbooks directly from the command line without GUI overhead or Qt window crashes:

```bash
/Applications/QGIS.app/Contents/MacOS/qgis_process run native:atlasexport \
  -- INPUT="../atlas/Master_Mapbooks.qgz" \
  -- LAYOUT="Atlas - Jordan" \
  -- OUTPUT="../data/Jordan_MGRS_Atlas.pdf"
```

---

## 🗺️ Master Project Strategy (Multi-Layout in One QGIS Project)

Rather than maintaining separate `.qgz` project files for every property, maintain a **Master QGIS Project** (`Master_Mapbooks.qgz`):

1. **Group Grid Layers**: Store all generated `.gpkg` grids in a single Layer Group named `MGRS Grids` in the Layers Panel. Uncheck grids you aren't currently viewing.
2. **Dedicated Layout Cards**: In **Layout Manager**, duplicate a master layout template for each property (e.g., `Atlas - Jordan`, `Atlas - Uwharrie`).
3. **Set Atlas Coverage Layer**: Open each layout's **Atlas Generation** tab and set the **Coverage Layer** to its corresponding GeoPackage layer (`jordan_mgrs_grid`, `uwharrie_national_forest_mgrs_grid`, etc.).
4. **Unified Styling**: All layouts reference the shared HTML widgets (`widgets/bottom_bar.html`) and master CSS stylesheet (`widgets/olive_theme.css`). Any aesthetic tweaks update across all map series simultaneously.

---

## 📑 Generated Sector Attribute Schema & QGIS Expressions

The automation script enriches grid features with attributes used directly by QGIS HTML expressions:

| Attribute Name | Data Type | Description / QGIS Expression | HTML Widget Usage |
| :--- | :--- | :--- | :--- |
| `GAMELAND_NAME` | String | Property title (e.g., `'Jordan Game Land'`) | `bottom_bar.html` |
| `QUAD_NAME` | String | USGS 7.5' Quadrangle or series title (default: `'USGS 7.5\' QUADRANGLE'`) | `bottom_bar.html` |
| `GRID_ZONE` | String | MGRS Grid Zone Designation (e.g., `'17S'`, `'18S'`) | `bottom_bar.html`, `mgrs.html` |
| `MGRS_100K` | String | MGRS 100,000 m Square Identifier (e.g., `'UJ'`, `'PV'`) | `bottom_bar.html`, `mgrs.html` |
| `MAG_DEC` | Real | Local magnetic declination angle in degrees | `declination.html` |
| `CONVERGENCE` | Real | Calculated grid convergence angle in degrees | `declination.html` |
| `GM_ANGLE` | Real | Net Grid-to-Magnetic angle (`abs(MAG_DEC) - CONVERGENCE`) | `declination.html` |
| `GM_MILS` | Integer | Net G-M angle converted to angular mils | `declination.html` |
| `AGENCY` | String | Managing state or federal agency | `bottom_bar.html` |

---

## 📦 Repository Hygiene & `.gitignore`

The repository includes a `.gitignore` to keep version control clean and prevent heavy binary bloat:

```gitignore
# --- Python & Environment (uv) ---
.venv/
__pycache__/
*.py[cod]

# --- System & Editor ---
.DS_Store
.vscode/
.idea/

# --- QGIS Lock & Backup Files ---
*.qgs~
*.qgz~
*.qgs.lock
*.qgz.lock

# --- Exported PDFs (Avoid 100MB GitHub limit) ---
*.pdf
data/*.pdf

# --- Temporary Scratch Files ---
scratch/
tmp/
```

---

## 🚀 Version Control Quickstart

```bash
git add .
git commit -m "Update README with generic multi-property workflow, list_gamelands utility, and master project architecture"
git push origin main
```


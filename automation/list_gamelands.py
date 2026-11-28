#!/usr/bin/env python3
"""
List & Search Game Land Names
-----------------------------
Utility script to inspect boundary files (KMZ, KML, GeoJSON, Shapefile, GeoPackage)
and display exact property names available for `step1_generate_grid.py`.

Usage:
  uv run python list_gamelands.py
  uv run python list_gamelands.py --boundary "../data/GameLands.kmz"
  uv run python list_gamelands.py --search "Jordan"
"""

import os
import sys
import zipfile
import tempfile
import argparse
import geopandas as gpd


def load_boundary(file_path: str) -> gpd.GeoDataFrame:
    """Loads vector boundary from GeoJSON, Shapefile, KML, or KMZ archives safely across PyOGRIO & Fiona backends."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input file not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    # Safely handle Fiona driver registration if Fiona is installed
    try:
        import fiona
        fiona.drvsupport.supported_drivers['KML'] = 'rw'
    except Exception:
        pass

    try:
        if hasattr(gpd.io.file, 'fiona') and gpd.io.file.fiona is not None:
            gpd.io.file.fiona.drvsupport.supported_drivers['KML'] = 'rw'
    except Exception:
        pass

    if ext == ".kmz":
        temp_dir = tempfile.mkdtemp()
        with zipfile.ZipFile(file_path, 'r') as kmz:
            kmz.extractall(temp_dir)
        
        kml_file = None
        for root, _, files in os.walk(temp_dir):
            for f in files:
                if f.endswith(".kml"):
                    kml_file = os.path.join(root, f)
                    break
        
        if not kml_file:
            raise ValueError(f"No valid KML file found inside KMZ: {file_path}")
            
        try:
            return gpd.read_file(kml_file)
        except Exception:
            return gpd.read_file(kml_file, driver='KML')

    elif ext == ".kml":
        try:
            return gpd.read_file(file_path)
        except Exception:
            return gpd.read_file(file_path, driver='KML')

    else:
        return gpd.read_file(file_path)


def main():
    parser = argparse.ArgumentParser(description="List all available Game Land property names from boundary file.")
    parser.add_argument("--boundary", default="../data/GameLands.kmz", help="Path to boundary file (KMZ, KML, GeoJSON, SHP)")
    parser.add_argument("--search", "-s", help="Optional search string to filter property names")
    args = parser.parse_args()

    # Resolve path relative to script directory if needed
    file_path = args.boundary
    if not os.path.isabs(file_path):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.abspath(os.path.join(base_dir, file_path))

    print(f"[*] Reading boundary file: {file_path}")
    try:
        gdf = load_boundary(file_path)
    except Exception as e:
        print(f"[!] Error loading file: {e}")
        sys.exit(1)

    # Detect name column
    name_col = None
    possible_cols = ["Name", "NAME", "name", "Gameland", "GAMELAND", "PROPERTY"]
    for col in possible_cols:
        if col in gdf.columns:
            name_col = col
            break

    if not name_col:
        print("[!] Warning: Could not find standard 'Name' attribute column.")
        print(f"    Available columns: {list(gdf.columns)}")
        string_cols = gdf.select_dtypes(include=['object']).columns.tolist()
        if string_cols:
            name_col = string_cols[0]
            print(f"    Using column: '{name_col}'")
        else:
            print("[!] No text columns found.")
            sys.exit(1)

    # Filter out empty/null names
    valid_gdf = gdf[gdf[name_col].notna()].copy()
    valid_gdf[name_col] = valid_gdf[name_col].astype(str).str.strip()

    if args.search:
        search_term = args.search.strip()
        filtered = valid_gdf[valid_gdf[name_col].str.contains(search_term, case=False, na=False)]
        print(f"[*] Search filter: '{search_term}' ({len(filtered)} matching features found)\n")
        names_summary = filtered[name_col].value_counts().sort_index()
    else:
        names_summary = valid_gdf[name_col].value_counts().sort_index()

    print(f"{'GAME LAND NAME':<45} | {'POLYGONS / FEATURES':<20}")
    print("-" * 70)
    for name, count in names_summary.items():
        print(f"{name:<45} | {count:<20}")

    print("-" * 70)
    print(f"Total Unique Properties: {len(names_summary)}")
    print(f"Total Features/Polygons: {names_summary.sum()}")
    print("\n💡 Tip: Copy exact name to use in step1_generate_grid.py, e.g.:")
    sample_name = names_summary.index[0] if len(names_summary) > 0 else "Jordan"
    print(f'   uv run python step1_generate_grid.py --name "{sample_name}"')


if __name__ == "__main__":
    main()


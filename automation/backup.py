#!/usr/bin/env python3
"""
Step 1: Standalone Headless Grid & Attribute Generator
------------------------------------------------------
Runs inside `~/Development/qgis-gamelands/automation/` using `uv run`.
Generates a 1,000m MGRS fishnet grid clipped to a Game Land boundary
and populates all dynamic attributes needed for QGIS HTML layout widgets.
"""

import os
import sys
import math
import zipfile
import tempfile
import argparse
from dataclasses import dataclass

import pandas as pd
import geopandas as gpd
import numpy as np
from shapely.geometry import box
import mgrs


@dataclass
class GridConfig:
    # Property & Project Metadata
    gameland_name: str = "Shocco Creek"
    state_agency: str = "NC Wildlife Resources Commission"
    default_quad_name: str = "SHOCCO SPRINGS 7.5"
    
    # Base Directories (Relative to `automation/` folder)
    project_root: str = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    input_boundary_rel: str = "../data/GameLands.kmz"
    output_gpkg_rel: str = "../data/shocco_creek_mgrs_grid.gpkg"
    
    # Grid Parameters
    grid_size_m: float = 1000.0
    buffer_m: float = 500.0
    
    # Geomagnetic Fallbacks
    default_grid_zone: str = "18S"
    default_100k_square: str = "UJ"
    default_mag_dec: float = -7.9

    def resolve_path(self, path_str: str) -> str:
        """Resolves relative paths against script location."""
        if os.path.isabs(path_str):
            return path_str
        base_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.abspath(os.path.join(base_dir, path_str))


def read_kml_file(kml_path: str) -> gpd.GeoDataFrame:
    """Safely reads all layers in a KML file using PyOGRIO or Fiona."""
    gdfs = []

    # Try PyOGRIO first - handles multi-layer KML properly
    try:
        import pyogrio
        layers = pyogrio.list_layers(kml_path)
        for l_info in layers:
            # PyOGRIO returns numpy arrays, not tuples - access via l_info.item(0)
            l_name = l_info.item(0)
            try:
                gdf = gpd.read_file(kml_path, layer=l_name, engine="pyogrio")
                if not gdf.empty and len(gdf) > 0:
                    gdfs.append(gdf)
            except Exception:
                pass
        if gdfs:
            crs_val = gdfs[0].crs
            combined = pd.concat(gdfs, ignore_index=True)
            return gpd.GeoDataFrame(combined, crs=crs_val)
    except Exception:
        pass

    # Try Fiona second
    try:
        import fiona
        fiona.drvsupport.supported_drivers['KML'] = 'rw'
        fiona.drvsupport.supported_drivers['LIBKML'] = 'rw'
        layers = fiona.listlayers(kml_path)
        for l_name in layers:
            try:
                gdf = gpd.read_file(kml_path, layer=l_name, engine="fiona")
                if not gdf.empty and len(gdf) > 0:
                    gdfs.append(gdf)
            except Exception:
                pass
        if gdfs:
            crs_val = gdfs[0].crs
            combined = pd.concat(gdfs, ignore_index=True)
            return gpd.GeoDataFrame(combined, crs=crs_val)
    except Exception:
        pass

    return gpd.read_file(kml_path)


def load_spatial_boundary(file_path: str) -> gpd.GeoDataFrame:
    """Loads vector boundary from GeoJSON, Shapefile, KML, or KMZ archives."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input file not found: {file_path}")

    root, ext = os.path.splitext(file_path)
    ext = ext.lower()

    if ext == ".kmz":
        print(f"    - Extracting KMZ archive: {os.path.basename(file_path)}")
        temp_dir = tempfile.mkdtemp()
        with zipfile.ZipFile(file_path, 'r') as kmz:
            kmz.extractall(temp_dir)
        
        kml_file = None
        for r_dir, _, files in os.walk(temp_dir):
            for f in files:
                if f.endswith(".kml"):
                    kml_file = os.path.join(r_dir, f)
                    break
        
        if not kml_file:
            raise ValueError(f"No valid KML file found inside KMZ: {file_path}")
            
        return read_kml_file(kml_file)

    elif ext == ".kml":
        return read_kml_file(kml_file)

    else:
        return gpd.read_file(file_path)


def extract_hab_from_description(desc: str, target_hab: str) -> bool:
    """
    Extract GML_HAB habitat code from an HTML description table.
    The description contains an HTML table with rows like:
        <tr><td>GML_HAB</td><td>HabitatCode</td></tr>
    Returns True if any row contains the target habitat code.
    """
    if not desc:
        return False
    
    # Look for GML_HAB = target_hab pattern in the table
    # Pattern matches: <td>GML_HAB</td><td>TARGET_HAB</td>
    import re
    pattern = r'<td>GML_HAB</td>.*?<td>' + re.escape(target_hab) + r'</td>'
    return bool(re.search(pattern, desc, re.DOTALL))


def build_mgrs_grid(config: GridConfig):
    input_path = config.resolve_path(config.input_boundary_rel)
    output_path = config.resolve_path(config.output_gpkg_rel)
    
    print(f"[*] Step 1: Processing Grid for '{config.gameland_name}'")
    print(f"    - Project Root:      {config.project_root}")
    print(f"    - Input Boundary:    {input_path}")
    print(f"    - Output GeoPackage: {output_path}")
    
    # 1. Ingest Boundary
    gdf_boundary = load_spatial_boundary(input_path)
    
    # Clean out empty, null, or invalid geometries immediately
    gdf_boundary = gdf_boundary[gdf_boundary.geometry.notna() & ~gdf_boundary.geometry.is_empty].copy()
    
    if gdf_boundary.empty:
        raise ValueError(f"No valid geometries found in boundary file: {input_path}")
    
    # Search for gameland name in the 'Name' column AND in the description table (GML_HAB)
    if config.gameland_name:
        matched_mask = pd.Series(False, index=gdf_boundary.index)
        
        # Match against Name column
        if 'Name' in gdf_boundary.columns:
            matched_mask |= gdf_boundary['Name'].astype(str).str.contains(config.gameland_name, case=False, na=False)
        
        # Also match against GML_HAB in description table
        hab_matches = pd.Series(False, index=gdf_boundary.index)
        for idx in gdf_boundary.index:
            if not matched_mask[idx] and 'description' in gdf_boundary.columns:
                desc = gdf_boundary.loc[idx, 'description']
                if extract_hab_from_description(desc, config.gameland_name):
                    hab_matches[idx] = True
        matched_mask |= hab_matches
        
        matches = gdf_boundary[matched_mask]
        if not matches.empty:
            print(f"    - Filtered boundary features matching '{config.gameland_name}' ({len(matches)} polygon(s))")
            gdf_boundary = matches
        else:
            print(f"    - Warning: No features matched '{config.gameland_name}' across attribute columns. Using full layer bounds.")
            
    # Re-clean after filtering
    gdf_boundary = gdf_boundary[gdf_boundary.geometry.notna() & ~gdf_boundary.geometry.is_empty].copy()
    
    if gdf_boundary.crs is None:
        print("    - Warning: Boundary CRS missing. Assuming EPSG:4326 (WGS84)...")
        gdf_boundary = gdf_boundary.set_crs("EPSG:4326")
        
    target_crs = gdf_boundary.estimate_utm_crs()
    print(f"    - Reprojecting boundary to local UTM ({target_crs.name})...")
    boundary_utm = gdf_boundary.to_crs(target_crs)
    
    # Compute bbox and buffer
    minx, miny, maxx, maxy = boundary_utm.total_bounds
    sz = config.grid_size_m
    buf = config.buffer_m
    
    snapped_minx = np.floor((minx - buf) / sz) * sz
    snapped_miny = np.floor((miny - buf) / sz) * sz
    snapped_maxx = np.ceil((maxx + buf) / sz) * sz
    snapped_maxy = np.ceil((maxy + buf) / sz) * sz
    
    # 3. Create Fishnet Polygon Cells
    x_coords = np.arange(snapped_minx, snapped_maxx, sz)
    y_coords = np.arange(snapped_miny, snapped_maxy, sz)
    
    cells = [box(x, y, x + sz, y + sz) for x in x_coords for y in y_coords]
    grid_gdf = gpd.GeoDataFrame({"geometry": cells}, crs=target_crs)
    
    # 4. Spatial Clip to Buffered Boundary
    buffered_geom = boundary_utm.union_all().buffer(buf)
    clipped_grid = grid_gdf[grid_gdf.intersects(buffered_geom)].copy().reset_index(drop=True)
    print(f"    - Generated {len(clipped_grid)} tiles (1,000m x 1,000m)")
    
    # 5. Enrich Features with MGRS & Magnetic Attributes
    grid_wgs84 = clipped_grid.to_crs("EPSG:4326")
    m_engine = mgrs.MGRS()
    
    gzds, hundred_ks, mag_decs, convergences, gm_angles, gm_mils = [], [], [], [], [], []
    
    for _, row in grid_wgs84.iterrows():
        centroid = row.geometry.centroid
        lon, lat = centroid.x, centroid.y
        
        try:
            code = m_engine.toMGRS(lat, lon)
            gzd = code[:3]
            sq = code[3:5]
        except Exception:
            gzd, sq = config.default_grid_zone, config.default_100k_square
            
        utm_zone = int((lon + 180) / 6) + 1
        cm_lon = (utm_zone * 6) - 183
        conv = (lon - cm_lon) * math.sin(math.radians(lat))
        
        mag_dec = config.default_mag_dec
        gm_angle = abs(mag_dec) - conv
        gm_mil = round(gm_angle * 17.7778)
        
        gzds.append(gzd)
        hundred_ks.append(sq)
        mag_decs.append(round(mag_dec, 2))
        convergences.append(round(conv, 2))
        gm_angles.append(round(gm_angle, 1))
        gm_mils.append(gm_mil)
        
    clipped_grid["GRID_ZONE"] = gzds
    clipped_grid["MGRS_100K"] = hundred_ks
    clipped_grid["MAG_DEC"] = mag_decs
    clipped_grid["CONVERGENCE"] = convergences
    clipped_grid["GM_ANGLE"] = gm_angles
    clipped_grid["GM_MILS"] = gm_mils
    clipped_grid["QUAD_NAME"] = config.default_quad_name
    clipped_grid["GAMELAND_NAME"] = config.gameland_name
    clipped_grid["AGENCY"] = config.state_agency
    
    # 6. Save GeoPackage Layer
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    clipped_grid.to_file(output_path, driver="GPKG", layer="mgrs_sector_grid")
    print(f"[✓] Step 1 Complete! Saved GeoPackage layer to: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 1 MGRS Grid Generator for QGIS Atlas")
    parser.add_argument("--boundary", help="Path to boundary file (GeoJSON, Shapefile, KMZ)")
    parser.add_argument("--name", help="Gameland property name (e.g. 'Shocco Creek')")
    parser.add_argument("--agency", help="Managing agency name")
    parser.add_argument("--output", help="Output GeoPackage path")
    args = parser.parse_args()
    
    cfg = GridConfig()
    if args.boundary: cfg.input_boundary_rel = args.boundary
    if args.name: cfg.gameland_name = args.name
    if args.agency: cfg.state_agency = args.agency
    if args.output: cfg.output_gpkg_rel = args.output
    
    build_mgrs_grid(cfg)

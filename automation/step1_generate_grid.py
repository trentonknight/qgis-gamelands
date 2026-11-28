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
from typing import Optional

import geopandas as gpd
import numpy as np
from shapely.geometry import box
import mgrs
import pyogrio


@dataclass
class GridConfig:
    # Property & Project Metadata
    gameland_name: str = ""
    state_agency: str = "NC Wildlife Resources Commission"
    default_quad_name: str = "USGS 7.5' QUADRANGLE"
    
    # Base Directories (Relative to `automation/` folder)
    project_root: str = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    input_boundary_rel: str = "../data/GameLands.kmz"
    output_gpkg_rel: str = ""
    
    # Grid Parameters
    grid_size_m: float = 1000.0
    buffer_m: float = 500.0
    
    # Geomagnetic Fallbacks
    default_grid_zone: str = "18S"
    default_100k_square: str = "UJ"
    default_mag_dec: float = -7.9

    def resolve_path(self, path_str: str) -> str:
        """Resolves relative paths against execution dir or project root."""
        if os.path.isabs(path_str):
            return path_str
        base_dir = os.path.dirname(os.path.abspath(__file__))
        resolved = os.path.abspath(os.path.join(base_dir, path_str))
        return resolved


def load_spatial_boundary(file_path: str, property_name: Optional[str] = None) -> gpd.GeoDataFrame:
    """Loads vector boundary safely across PyOGRIO and Fiona backends, searching layers if multi-layer."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input file not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    # Safely enable KML driver on fiona if fiona is installed
    try:
        import fiona
        fiona.drvsupport.supported_drivers['KML'] = 'rw'
    except Exception:
        pass

    target_file = file_path
    if ext == ".kmz":
        print(f"    - Extracting KMZ archive: {os.path.basename(file_path)}")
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
        target_file = kml_file

    # Inspect layers using pyogrio if multi-layer
    layers = []
    try:
        layers_info = pyogrio.list_layers(target_file)
        layers = [l[0] for l in layers_info]
    except Exception:
        pass

    matched_layer = None
    if layers and property_name:
        for l in layers:
            if property_name.lower() in l.lower():
                matched_layer = l
                break

    if matched_layer:
        print(f"    - Loaded specific layer for '{property_name}': '{matched_layer}'")
        try:
            return gpd.read_file(target_file, layer=matched_layer)
        except Exception:
            return gpd.read_file(target_file, layer=matched_layer, driver='KML')

    # Fallback to single layer / default read
    try:
        return gpd.read_file(target_file)
    except Exception:
        return gpd.read_file(target_file, driver='KML')


def build_mgrs_grid(config: GridConfig):
    if not config.gameland_name:
        raise ValueError("Gameland property name (--name) is required.")
    
    # Derive output filename dynamically if not explicitly set
    if not config.output_gpkg_rel:
        clean_name = config.gameland_name.lower().replace(" ", "_").replace("(", "").replace(")", "").replace("-", "_")
        config.output_gpkg_rel = f"../data/{clean_name}_mgrs_grid.gpkg"

    input_path = config.resolve_path(config.input_boundary_rel)
    output_path = config.resolve_path(config.output_gpkg_rel)
    
    print(f"[*] Step 1: Processing Grid for '{config.gameland_name}'")
    print(f"    - Project Root:     {config.project_root}")
    print(f"    - Input Boundary:   {input_path}")
    print(f"    - Output GeoPackage:{output_path}")
    
    # 1. Ingest Boundary and Auto-Detect local UTM CRS
    gdf_boundary = load_spatial_boundary(input_path, config.gameland_name)
    
    # Filter by property name if layer contains multiple gamelands inside attributes
    if "Name" in gdf_boundary.columns and config.gameland_name:
        matches = gdf_boundary[gdf_boundary["Name"].str.contains(config.gameland_name, case=False, na=False)]
        if not matches.empty:
            print(f"    - Filtered attribute features matching '{config.gameland_name}' ({len(matches)} polygon(s))")
            gdf_boundary = matches
            
    target_crs = gdf_boundary.estimate_utm_crs()
    print(f"    - Reprojecting boundary to local UTM ({target_crs.name})...")
    boundary_utm = gdf_boundary.to_crs(target_crs)
    
    # 2. Compute Snapped Bounding Box with Buffer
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
    buffered_geom = boundary_utm.unary_union.buffer(buf)
    clipped_grid = grid_gdf[grid_gdf.intersects(buffered_geom)].copy().reset_index(drop=True)
    print(f"    - Generated {len(clipped_grid)} tiles (1,000m x 1,000m)")
    
    # 5. Enrich Features with MGRS & Magnetic Attributes
    grid_wgs84 = clipped_grid.to_crs("EPSG:4326")
    m_engine = mgrs.MGRS()
    
    gzds, hundred_ks, mag_decs, convergences, gm_angles, gm_mils = [], [], [], [], [], []
    
    for _, row in grid_wgs84.iterrows():
        centroid = row.geometry.centroid
        lon, lat = centroid.x, centroid.y
        
        # MGRS GZD & 100k Square Parsing
        try:
            code = m_engine.toMGRS(lat, lon)
            gzd = code[:3]
            sq = code[3:5]
        except Exception:
            gzd, sq = config.default_grid_zone, config.default_100k_square
            
        # Grid Convergence calculation
        utm_zone = int((lon + 180) / 6) + 1
        cm_lon = (utm_zone * 6) - 183
        conv = (lon - cm_lon) * math.sin(math.radians(lat))
        
        # Net G-M Angle & MILS
        mag_dec = config.default_mag_dec
        gm_angle = abs(mag_dec) - conv
        gm_mil = round(gm_angle * 17.7778)
        
        gzds.append(gzd)
        hundred_ks.append(sq)
        mag_decs.append(round(mag_dec, 2))
        convergences.append(round(conv, 2))
        gm_angles.append(round(gm_angle, 1))
        gm_mils.append(gm_mil)
        
    # Assign attributes used by HTML layout expressions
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
    print(f"[✓] Step 1 Complete! Saved GeoPackage layer to:\n    {output_path}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Step 1 MGRS Grid Generator for QGIS Atlas")
    parser.add_argument("--boundary", help="Path to boundary file (GeoJSON, Shapefile, KMZ)")
    parser.add_argument("--name", required=True, help="Gameland property name (e.g. 'Uwharrie National Forest' or 'Jordan')")
    parser.add_argument("--agency", help="Managing agency name")
    parser.add_argument("--quad", help="USGS Quadrangle or Map Series Title (default: 'USGS 7.5\' QUADRANGLE')")
    parser.add_argument("--output", help="Output GeoPackage path (defaults to '../data/<name>_mgrs_grid.gpkg')")
    args = parser.parse_args()
    
    cfg = GridConfig()
    if args.boundary: cfg.input_boundary_rel = args.boundary
    if args.name: cfg.gameland_name = args.name
    if args.agency: cfg.state_agency = args.agency
    if args.quad: cfg.default_quad_name = args.quad
    if args.output: cfg.output_gpkg_rel = args.output
    
    build_mgrs_grid(cfg)


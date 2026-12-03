#!/usr/bin/env python3
"""
batch_convert_kmz_to_gpkg.py

Batch converts all KMZ/KML files in a directory (or a single KMZ file) into clean GeoPackage (.gpkg) files.
Optionally pairs sidecar .qml style files alongside the converted .gpkg files for zero-click QGIS styling.
"""

import argparse
import os
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import geopandas as gpd
from shapely.geometry import Point, LineString, Polygon

def parse_kml_coordinates(coords_str, geom_type):
    coords = []
    for chunk in coords_str.strip().split():
        parts = chunk.split(',')
        if len(parts) >= 2:
            try:
                lon = float(parts[0])
                lat = float(parts[1])
                coords.append((lon, lat))
            except ValueError:
                continue

    if not coords:
        return None

    if geom_type == 'Point':
        return Point(coords[0])
    elif geom_type == 'LineString':
        return LineString(coords) if len(coords) >= 2 else None
    elif geom_type == 'Polygon':
        return Polygon(coords) if len(coords) >= 3 else None
    return None

def parse_kml_file(kml_path):
    tree = ET.parse(kml_path)
    root = tree.getroot()

    # Handle KML namespaces
    ns = {'kml': 'http://www.opengis.net/kml/2.2'}
    if not root.tag.endswith('kml'):
        # Try finding namespace dynamically
        tag_ns = root.tag.split('}')[0].strip('{') if '}' in root.tag else ''
        if tag_ns:
            ns = {'kml': tag_ns}
        else:
            ns = {'kml': ''}

    features = []

    # Find all Placemarks
    placemarks = root.findall('.//kml:Placemark', ns) if ns['kml'] else root.findall('.//Placemark')
    
    for pm in placemarks:
        name_elem = pm.find('kml:name', ns) if ns['kml'] else pm.find('name')
        name = name_elem.text.strip() if name_elem is not None and name_elem.text else 'Unnamed'

        desc_elem = pm.find('kml:description', ns) if ns['kml'] else pm.find('description')
        desc = desc_elem.text.strip() if desc_elem is not None and desc_elem.text else ''

        geom = None
        # Check Point
        pt_elem = pm.find('.//kml:Point/kml:coordinates', ns) if ns['kml'] else pm.find('.//Point/coordinates')
        if pt_elem is not None and pt_elem.text:
            geom = parse_kml_coordinates(pt_elem.text, 'Point')

        # Check LineString
        if geom is None:
            ls_elem = pm.find('.//kml:LineString/kml:coordinates', ns) if ns['kml'] else pm.find('.//LineString/coordinates')
            if ls_elem is not None and ls_elem.text:
                geom = parse_kml_coordinates(ls_elem.text, 'LineString')

        # Check Polygon
        if geom is None:
            poly_elem = pm.find('.//kml:Polygon//kml:coordinates', ns) if ns['kml'] else pm.find('.//Polygon//coordinates')
            if poly_elem is not None and poly_elem.text:
                geom = parse_kml_coordinates(poly_elem.text, 'Polygon')

        if geom is not None:
            features.append({
                'Name': name,
                'Description': desc,
                'geometry': geom
            })

    if not features:
        return None

    gdf = gpd.GeoDataFrame(features, crs="EPSG:4326")
    return gdf

def convert_single_kmz(kmz_path: Path, output_dir: Path, qml_style: Path = None):
    print(f"[*] Processing: {kmz_path.name}")
    output_gpkg = output_dir / f"{kmz_path.stem}.gpkg"
    
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        kml_file = None
        
        if kmz_path.suffix.lower() == '.kmz':
            with zipfile.ZipFile(kmz_path, 'r') as zf:
                zf.extractall(tmp_path)
            kml_files = list(tmp_path.glob("*.kml")) + list(tmp_path.rglob("*.kml"))
            if not kml_files:
                print(f"  [!] No KML found inside {kmz_path.name}")
                return False
            kml_file = kml_files[0]
        elif kmz_path.suffix.lower() == '.kml':
            kml_file = kmz_path
        else:
            print(f"  [!] Unsupported file format: {kmz_path.name}")
            return False

        gdf = parse_kml_file(kml_file)
        if gdf is None or gdf.empty:
            print(f"  [!] Could not parse features from {kmz_path.name}")
            return False

        gdf.to_file(output_gpkg, driver="GPKG")
        print(f"  [✓] Converted {len(gdf)} feature(s) -> {output_gpkg}")

        if qml_style and qml_style.exists():
            sidecar_qml = output_dir / f"{kmz_path.stem}.qml"
            with open(qml_style, 'r') as src, open(sidecar_qml, 'w') as dst:
                dst.write(src.read())
            print(f"  [✓] Paired sidecar QML style -> {sidecar_qml}")

    return True

def main():
    parser = argparse.ArgumentParser(description="Batch convert KMZ/KML files to GeoPackage with optional QML styles.")
    parser.add_argument("--input", "-i", default="../data", help="Input KMZ file or directory containing KMZ files (default: ../data)")
    parser.add_argument("--output", "-o", default="../data/gpkg", help="Output directory for GeoPackage files (default: ../data/gpkg)")
    parser.add_argument("--qml", "-q", default=None, help="Optional QML style file to copy as sidecar for point layers")

    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    qml_style = Path(args.qml) if args.qml else None

    if input_path.is_file():
        kmz_files = [input_path]
    elif input_path.is_dir():
        kmz_files = list(input_path.glob("*.kmz")) + list(input_path.glob("*.kml"))
    else:
        print(f"[!] Input path does not exist: {input_path}")
        sys.exit(1)

    if not kmz_files:
        print(f"[!] No KMZ or KML files found in {input_path}")
        sys.exit(0)

    print(f"[*] Found {len(kmz_files)} file(s) to convert...")
    success_count = 0
    for kmz_file in kmz_files:
        if convert_single_kmz(kmz_file, output_dir, qml_style):
            success_count += 1

    print(f"\n[✓] Successfully converted {success_count}/{len(kmz_files)} KMZ file(s) to GeoPackage in '{output_dir}'.")

if __name__ == "__main__":
    main()

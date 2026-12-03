#!/usr/bin/env python3
"""
convert_kmz_to_gpkg.py
======================
Converts NC Game Lands Access Points KMZ into a clean GeoPackage (.gpkg).
Optionally copies a sidecar .qml file alongside the output GPKG for automatic styling in QGIS.

Usage:
    uv run python convert_kmz_to_gpkg.py \
      --input "../data/GameLands_AccessPoints.kmz" \
      --output "../data/gpkg/GameLands_AccessPoints.gpkg" \
      --qml "../data/gpkg/GameLands_AccessPoints.qml"
"""

import os
import sys
import shutil
import zipfile
import argparse
import xml.etree.ElementTree as ET
import geopandas as gpd
from shapely.geometry import Point

def parse_kml(kml_path):
    tree = ET.parse(kml_path)
    root = tree.getroot()

    # Detect KML namespace dynamically
    ns_uri = 'http://www.opengis.net/kml/2.2'
    if root.tag.startswith('{'):
        ns_uri = root.tag.split('}')[0].strip('{')
    ns = {'kml': ns_uri} if ns_uri else {}

    records = []
    placemarks = root.findall('.//kml:Placemark', ns) if ns else root.findall('.//Placemark')

    for pm in placemarks:
        name_elem = pm.find('kml:name', ns) if ns else pm.find('name')
        name = name_elem.text.strip() if (name_elem is not None and name_elem.text) else "Access Point"

        desc_elem = pm.find('kml:description', ns) if ns else pm.find('description')
        desc = desc_elem.text.strip() if (desc_elem is not None and desc_elem.text) else ""

        coord_elem = pm.find('.//kml:coordinates', ns) if ns else pm.find('.//coordinates')
        if coord_elem is not None and coord_elem.text:
            raw_coords = coord_elem.text.strip().split()
            if raw_coords:
                parts = raw_coords[0].split(',')
                if len(parts) >= 2:
                    try:
                        lon = float(parts[0])
                        lat = float(parts[1])
                        records.append({
                            'Name': name,
                            'Description': desc,
                            'geometry': Point(lon, lat)
                        })
                    except ValueError:
                        continue
    return records

def convert_kmz_to_gpkg(kmz_path, gpkg_path, qml_source=None):
    if not os.path.exists(kmz_path):
        print(f"[-] Input file not found: {kmz_path}")
        return False

    temp_dir = os.path.join(os.path.dirname(os.path.abspath(gpkg_path)), "_temp_kmz_extract")
    os.makedirs(temp_dir, exist_ok=True)

    records = []
    try:
        if zipfile.is_zipfile(kmz_path):
            with zipfile.ZipFile(kmz_path, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)

            kml_file = None
            for root_dir, dirs, files in os.walk(temp_dir):
                for f in files:
                    if f.lower().endswith('.kml'):
                        kml_file = os.path.join(root_dir, f)
                        break
                if kml_file:
                    break

            if kml_file:
                records = parse_kml(kml_file)
        else:
            # Direct KML input
            records = parse_kml(kmz_path)
    finally:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir, ignore_errors=True)

    if not records:
        print("[-] No valid point features extracted from input.")
        return False

    gdf = gpd.GeoDataFrame(records, crs="EPSG:4326")

    out_dir = os.path.dirname(os.path.abspath(gpkg_path))
    os.makedirs(out_dir, exist_ok=True)

    print(f"[*] Writing clean GeoPackage layer ({len(gdf)} features) -> {gpkg_path}")
    gdf.to_file(gpkg_path, driver="GPKG", layer="access_points")
    print(f"[✓] GeoPackage successfully created!")

    if qml_source and os.path.exists(qml_source):
        base_name = os.path.splitext(os.path.abspath(gpkg_path))[0]
        qml_dest = f"{base_name}.qml"
        if os.path.abspath(qml_source) != os.path.abspath(qml_dest):
            shutil.copy(qml_source, qml_dest)
        print(f"[✓] Paired sidecar QML style -> {qml_dest}")
        print("\n🚀 DONE! Drag 'GameLands_AccessPoints.gpkg' into QGIS.")

    return True

def main():
    parser = argparse.ArgumentParser(description="Convert KMZ points into a clean GeoPackage with optional sidecar QML style.")
    parser.add_argument("--input", "-i", required=True, help="Input KMZ/KML file path")
    parser.add_argument("--output", "-o", default="../data/gpkg/GameLands_AccessPoints.gpkg", help="Output GPKG path")
    parser.add_argument("--qml", "-q", help="Optional QML style file path to copy as sidecar")
    args = parser.parse_args()

    convert_kmz_to_gpkg(args.input, args.output, args.qml)

if __name__ == "__main__":
    main()

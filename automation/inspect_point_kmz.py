#!/usr/bin/env python3
"""
Point KMZ Inspector & Icon Extractor
------------------------------------
Utility script to inspect KML/KMZ point features (e.g. GameLands_AccessPoints.kmz),
extract embedded icon images, parse point feature categories, and inspect style links.

Usage:
  uv run python inspect_point_kmz.py --input "../data/GameLands_AccessPoints.kmz"
  uv run python inspect_point_kmz.py --input "../data/GameLands_AccessPoints.kmz" --extract-icons
"""

import os
import sys
import zipfile
import tempfile
import argparse
import xml.etree.ElementTree as ET
from collections import Counter


def parse_kml_styles_and_placemarks(kml_path: str):
    tree = ET.parse(kml_path)
    root = tree.getroot()

    # Handle KML XML namespaces dynamically
    ns = ""
    if root.tag.startswith("{"):
        ns = root.tag.split("}")[0] + "}"

    styles = {}
    # Extract <Style id="...">
    for style in root.iter(f"{ns}Style"):
        style_id = style.attrib.get("id")
        icon_href = None
        icon_style = style.find(f"{ns}IconStyle")
        if icon_style is not None:
            icon = icon_style.find(f"{ns}Icon")
            if icon is not None:
                href = icon.find(f"{ns}href")
                if href is not None and href.text:
                    icon_href = href.text.strip()
        if style_id:
            styles[style_id] = icon_href

    # Extract <Placemark> point features
    placemarks = []
    for pm in root.iter(f"{ns}Placemark"):
        name_elem = pm.find(f"{ns}name")
        name = name_elem.text.strip() if name_elem is not None and name_elem.text else "Unnamed Point"
        
        style_url_elem = pm.find(f"{ns}styleUrl")
        style_url = style_url_elem.text.strip().replace("#", "") if style_url_elem is not None and style_url_elem.text else None

        # Check geometry for Point
        point_elem = pm.find(f"{ns}Point")
        is_point = point_elem is not None

        desc_elem = pm.find(f"{ns}description")
        desc = desc_elem.text.strip() if desc_elem is not None and desc_elem.text else ""

        if is_point:
            icon_file = styles.get(style_url) if style_url else None
            placemarks.append({
                "name": name,
                "style_url": style_url,
                "icon_file": icon_file,
                "description": desc
            })

    return styles, placemarks


def inspect_kmz(file_path: str, extract_dir: str = None):
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input file not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()
    temp_dir = tempfile.mkdtemp()

    if ext == ".kmz":
        print(f"[*] Extracting KMZ archive: {os.path.basename(file_path)}")
        with zipfile.ZipFile(file_path, 'r') as kmz:
            kmz.extractall(temp_dir)
            
            # If requested, save embedded icon images
            if extract_dir:
                os.makedirs(extract_dir, exist_ok=True)
                extracted_count = 0
                for item in kmz.namelist():
                    if item.lower().endswith(('.png', '.gif', '.jpg', '.jpeg', '.svg')):
                        kmz.extract(item, extract_dir)
                        extracted_count += 1
                if extracted_count > 0:
                    print(f"[✓] Extracted {extracted_count} embedded icon image(s) to: {extract_dir}")
                else:
                    print(f"[!] No embedded image files (.png/.svg/.gif) were found inside {os.path.basename(file_path)}.")

        kml_file = None
        for root_dir, _, files in os.walk(temp_dir):
            for f in files:
                if f.endswith(".kml"):
                    kml_file = os.path.join(root_dir, f)
                    break
        if not kml_file:
            raise ValueError("No valid KML file found inside KMZ archive.")
    elif ext == ".kml":
        kml_file = file_path
    else:
        raise ValueError(f"Unsupported file extension: {ext}")

    styles, placemarks = parse_kml_styles_and_placemarks(kml_file)
    print(f"[✓] Discovered {len(placemarks)} point feature(s) and {len(styles)} style definition(s).\n")

    if not placemarks:
        print("[!] No point placemarks found in dataset.")
        return

    # Group features by name/type
    categories = Counter([p["name"] for p in placemarks])
    
    print(f"{'POINT FEATURE CATEGORY':<45} | {'COUNT':<10} | {'ORIGINAL ICON SOURCE'}")
    print("-" * 85)
    for cat_name, count in categories.most_common():
        sample_pm = next((p for p in placemarks if p["name"] == cat_name), None)
        icon_src = sample_pm["icon_file"] if sample_pm and sample_pm["icon_file"] else "Default / None"
        if len(icon_src) > 35:
            icon_src = icon_src[:32] + "..."
        print(f"{cat_name:<45} | {count:<10} | {icon_src}")
    print("-" * 85)
    print(f"Total Point Features: {len(placemarks)}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect KML/KMZ point features and extract icon styles.")
    parser.add_argument("--input", "-i", default="../data/GameLands_AccessPoints.kmz", help="Path to point KMZ/KML file")
    parser.add_argument("--extract-icons", action="store_true", help="Extract embedded icon images from KMZ archive")
    parser.add_argument("--outdir", default="../data/icons", help="Directory to save extracted icon images")
    args = parser.parse_args()

    # Resolve path relative to script location if needed
    input_path = args.input
    if not os.path.isabs(input_path):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        input_path = os.path.abspath(os.path.join(base_dir, input_path))

    inspect_kmz(input_path, extract_dir=args.outdir if args.extract_icons else None)

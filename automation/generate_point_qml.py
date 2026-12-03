#!/usr/bin/env python3
"""
Generate QGIS Layer Style (.qml) for Point Features
--------------------------------------------------
Reads a KML/KMZ point dataset and extracted icon folder to generate a 
QGIS Categorized `.qml` style file. Points are rendered using raster image markers
pointing to local icon paths (e.g., `../data/icons/icon_1.png`).

Usage:
  uv run python generate_point_qml.py --input "../data/GameLands_AccessPoints.kmz" --icons "../data/icons" --output "../templates/access_points.qml"
"""

import os
import sys
import zipfile
import tempfile
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_kml_styles_and_features(kml_path: str):
    """Parses KML file to map Style IDs to icon hrefs and feature names to styles."""
    tree = ET.parse(kml_path)
    root = tree.getroot()

    # Handle KML namespace
    ns = {'kml': 'http://www.opengis.net/kml/2.2'}
    if not root.tag.endswith('kml'):
        # Try finding namespace dynamically
        ns_url = root.tag.split('}')[0].strip('{') if '}' in root.tag else 'http://www.opengis.net/kml/2.2'
        ns = {'kml': ns_url}

    # 1. Extract Style / StyleMap ID -> Icon Href mapping
    style_icon_map = {}
    
    # Direct <Style id="..."> <IconStyle> <Icon> <href>
    for style in root.findall('.//kml:Style', ns):
        style_id = style.attrib.get('id')
        if not style_id:
            continue
        href_elem = style.find('.//kml:IconStyle/kml:Icon/kml:href', ns)
        if href_elem is not None and href_elem.text:
            style_icon_map[f"#{style_id}"] = href_elem.text.strip()
            style_icon_map[style_id] = href_elem.text.strip()

    # <StyleMap id="..."> -> <Pair> <key>normal</key> <styleUrl>
    for stylemap in root.findall('.//kml:StyleMap', ns):
        map_id = stylemap.attrib.get('id')
        if not map_id:
            continue
        for pair in stylemap.findall('./kml:Pair', ns):
            key = pair.find('./kml:key', ns)
            style_url = pair.find('./kml:styleUrl', ns)
            if key is not None and key.text == 'normal' and style_url is not None and style_url.text:
                target_url = style_url.text.strip()
                if target_url in style_icon_map:
                    style_icon_map[f"#{map_id}"] = style_icon_map[target_url]
                    style_icon_map[map_id] = style_icon_map[target_url]

    # 2. Extract Placemarks: Name, styleUrl, Icon Href
    categories = {}
    for placemark in root.findall('.//kml:Placemark', ns):
        name_elem = placemark.find('./kml:name', ns)
        style_elem = placemark.find('./kml:styleUrl', ns)
        
        name = name_elem.text.strip() if name_elem is not None and name_elem.text else "Access Point"
        style_url = style_elem.text.strip() if style_elem is not None and style_elem.text else ""
        
        icon_href = style_icon_map.get(style_url, style_icon_map.get(style_url.lstrip('#'), ""))
        
        if name not in categories:
            categories[name] = icon_href

    return categories, style_icon_map


def build_qml_style(categories: dict, icon_dir_rel: str = "../data/icons") -> str:
    """Generates a QGIS .qml XML string using Categorized Symbol renderer with RasterMarker layers."""
    qgis_element = ET.Element("qgis", {
        "version": "3.28.0-Firenze",
        "styleCategories": "AllStyleCategories",
        "hasScaleBasedVisibilityFlag": "0",
        "minScale": "100000000",
        "maxScale": "0"
    })

    renderer = ET.SubElement(qgis_element, "renderer-v2", {
        "type": "categorizedSymbol",
        "attr": "Name",
        "enableorderby": "0",
        "symbollevels": "0"
    })

    categories_elem = ET.SubElement(renderer, "categories")
    symbols_elem = ET.SubElement(renderer, "symbols")

    idx = 0
    for cat_name, icon_href in sorted(categories.items()):
        symbol_name = str(idx)
        
        # Determine relative image filename
        icon_filename = os.path.basename(icon_href) if icon_href else "default_icon.png"
        rel_image_path = f"{icon_dir_rel}/{icon_filename}"

        # 1. Category XML Entry
        ET.SubElement(categories_elem, "category", {
            "symbol": symbol_name,
            "value": cat_name,
            "label": cat_name,
            "render": "true"
        })

        # 2. Symbol Entry (RasterMarker)
        symbol = ET.SubElement(symbols_elem, "symbol", {
            "name": symbol_name,
            "type": "marker",
            "alpha": "1",
            "clip_to_extent": "1",
            "force_rhr": "0"
        })

        # Symbol Layer (RasterMarker)
        layer = ET.SubElement(symbol, "layer", {
            "class": "RasterMarker",
            "pass": "0",
            "locked": "0",
            "enabled": "1"
        })

        # Symbol Properties
        props = [
            ("alpha", "1"),
            ("angle", "0"),
            ("fixed_rate", "0"),
            ("image_path", rel_image_path),
            ("horizontal_anchor_point", "1"),
            ("vertical_anchor_point", "1"),
            ("offset", "0,0"),
            ("offset_map_unit_scale", "3x:0,0,0,0,0,0"),
            ("offset_unit", "MM"),
            ("scale_method", "diameter"),
            ("size", "6"),
            ("size_map_unit_scale", "3x:0,0,0,0,0,0"),
            ("size_unit", "MM")
        ]

        for k, v in props:
            ET.SubElement(layer, "prop", {"k": k, "v": v})

        idx += 1

    return ET.tostring(qgis_element, encoding="unicode")


def main():
    parser = argparse.ArgumentParser(description="Generate QGIS Layer Style (.qml) from KMZ/KML point datasets.")
    parser.add_argument("--input", "-i", required=True, help="Path to input point KMZ/KML file")
    parser.add_argument("--icons", default="../data/icons", help="Relative path to icons folder (default: ../data/icons)")
    parser.add_argument("--output", "-o", default="../templates/access_points.qml", help="Output QML file path")
    args = parser.parse_args()

    input_path = os.path.abspath(args.input)
    if not os.path.exists(input_path):
        print(f"[!] Error: Input file not found: {input_path}")
        sys.exit(1)

    print(f"[*] Reading point dataset: {input_path}")
    ext = os.path.splitext(input_path)[1].lower()

    if ext == ".kmz":
        temp_dir = tempfile.mkdtemp()
        with zipfile.ZipFile(input_path, 'r') as kmz:
            kmz.extractall(temp_dir)
        kml_file = None
        for root_dir, _, files in os.walk(temp_dir):
            for f in files:
                if f.endswith(".kml"):
                    kml_file = os.path.join(root_dir, f)
                    break
        if not kml_file:
            print("[!] Error: No KML file found inside KMZ.")
            sys.exit(1)
    else:
        kml_file = input_path

    categories, _ = parse_kml_styles_and_features(kml_file)
    print(f"[✓] Parsed {len(categories)} unique category styles.")

    qml_content = build_qml_style(categories, icon_dir_rel=args.icons)

    out_path = os.path.abspath(args.output)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
        f.write(qml_content)

    print(f"[✓] Successfully generated QGIS Style File:\n    {out_path}")
    print("\n💡 How to apply in QGIS:")
    print("   1. Right-click your point GeoPackage layer in QGIS ➔ Properties ➔ Symbology")
    print("   2. Click 'Style' dropdown at bottom ➔ 'Load Style...'")
    print("   3. Select the generated '.qml' file.")


if __name__ == "__main__":
    main()

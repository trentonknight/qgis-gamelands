#!/usr/bin/env python3
"""
generate_rulebased_qml.py
Generates a Rule-Based QGIS Layer Style (.qml) with full QGIS 3.x Option Map support.
"""
import os
import argparse
import xml.etree.ElementTree as ET
import uuid

NPS_SVGS = {
    "parking": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">
  <rect x="5" y="5" width="90" height="90" rx="15" fill="#2E4A21" stroke="#FFFFFF" stroke-width="5"/>
  <text x="50" y="72" font-family="Arial, Helvetica, sans-serif" font-weight="bold" font-size="62" text-anchor="middle" fill="#FFFFFF">P</text>
</svg>''',

    "boat_launch": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">
  <rect x="5" y="5" width="90" height="90" rx="15" fill="#1B4965" stroke="#FFFFFF" stroke-width="5"/>
  <path d="M 18 54 L 32 68 L 76 68 L 86 54 Z" fill="#FFFFFF"/>
  <path d="M 48 20 L 48 48 L 70 48 Z" fill="#FFFFFF"/>
  <path d="M 10 76 Q 25 70 40 76 T 70 76 T 100 76" fill="none" stroke="#62B6CB" stroke-width="5"/>
  <path d="M 10 85 Q 25 79 40 85 T 70 85 T 100 85" fill="none" stroke="#62B6CB" stroke-width="4"/>
</svg>''',

    "shooting_range": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">
  <rect x="5" y="5" width="90" height="90" rx="15" fill="#780000" stroke="#FFFFFF" stroke-width="5"/>
  <circle cx="50" cy="50" r="32" fill="none" stroke="#FFFFFF" stroke-width="6"/>
  <circle cx="50" cy="50" r="20" fill="none" stroke="#FFFFFF" stroke-width="5"/>
  <circle cx="50" cy="50" r="8" fill="#FFFFFF"/>
  <line x1="50" y1="8" x2="50" y2="92" stroke="#FFFFFF" stroke-width="5"/>
  <line x1="8" y1="50" x2="92" y2="50" stroke="#FFFFFF" stroke-width="5"/>
</svg>''',

    "information": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">
  <rect x="5" y="5" width="90" height="90" rx="15" fill="#2D6A4F" stroke="#FFFFFF" stroke-width="5"/>
  <circle cx="50" cy="28" r="8" fill="#FFFFFF"/>
  <rect x="42" y="42" width="16" height="38" rx="4" fill="#FFFFFF"/>
</svg>''',

    "gate": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">
  <rect x="5" y="5" width="90" height="90" rx="15" fill="#4A4E69" stroke="#FFFFFF" stroke-width="5"/>
  <rect x="18" y="22" width="12" height="56" fill="#FFFFFF"/>
  <rect x="70" y="22" width="12" height="56" fill="#FFFFFF"/>
  <rect x="15" y="32" width="70" height="10" fill="#F2E9E4"/>
  <rect x="15" y="54" width="70" height="10" fill="#F2E9E4"/>
</svg>''',

    "waterfowl": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">
  <rect x="5" y="5" width="90" height="90" rx="15" fill="#2C5E3B" stroke="#FFFFFF" stroke-width="5"/>
  <path d="M 22 55 C 28 40 42 40 54 48 C 64 38 74 40 84 45 C 80 65 60 70 40 68 C 28 67 18 62 22 55 Z" fill="#FFFFFF"/>
  <circle cx="72" cy="42" r="3" fill="#2C5E3B"/>
  <path d="M 84 45 L 94 48 L 84 52 Z" fill="#E9C46A"/>
  <path d="M 12 78 Q 30 73 50 78 T 88 78" fill="none" stroke="#A8DADC" stroke-width="4"/>
</svg>''',

    "camping": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">
  <rect x="5" y="5" width="90" height="90" rx="15" fill="#582F0E" stroke="#FFFFFF" stroke-width="5"/>
  <polygon points="50,18 14,76 86,76" fill="#FFFFFF"/>
  <polygon points="50,18 50,76 72,76" fill="#DDDDDD"/>
  <polygon points="50,44 34,76 66,76" fill="#582F0E"/>
</svg>''',

    "generic_poi": '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">
  <circle cx="50" cy="50" r="42" fill="#3A5A40" stroke="#FFFFFF" stroke-width="6"/>
  <circle cx="50" cy="50" r="16" fill="#FFFFFF"/>
</svg>'''
}

RULE_DEFINITIONS = [
    {
        "label": "Boating Access Ramp",
        "icon": "boat_launch",
        "filter": "\"Name\" ILIKE '%boat%' OR \"Name\" ILIKE '%ramp%' OR \"Name\" ILIKE '%launch%' OR \"Name\" ILIKE '%boating%' OR \"name\" ILIKE '%boat%' OR \"name\" ILIKE '%ramp%'"
    },
    {
        "label": "Shooting Range",
        "icon": "shooting_range",
        "filter": "\"Name\" ILIKE '%range%' OR \"Name\" ILIKE '%shooting%' OR \"name\" ILIKE '%range%'"
    },
    {
        "label": "Gate / Barrier",
        "icon": "gate",
        "filter": "\"Name\" ILIKE '%gate%' OR \"Name\" ILIKE '%barrier%' OR \"name\" ILIKE '%gate%'"
    },
    {
        "label": "Waterfowl Impoundment",
        "icon": "waterfowl",
        "filter": "\"Name\" ILIKE '%impoundment%' OR \"Name\" ILIKE '%waterfowl%' OR \"Name\" ILIKE '%duck%'"
    },
    {
        "label": "Information Kiosk",
        "icon": "information",
        "filter": "\"Name\" ILIKE '%kiosk%' OR \"Name\" ILIKE '%info%' OR \"Name\" ILIKE '%sign%'"
    },
    {
        "label": "Camping Area",
        "icon": "camping",
        "filter": "\"Name\" ILIKE '%camp%' OR \"Name\" ILIKE '%campsite%'"
    },
    {
        "label": "Hunter Parking Area",
        "icon": "parking",
        "filter": "\"Name\" ILIKE '%park%' OR \"Name\" ILIKE '%access%' OR \"Name\" ILIKE '%lot%' OR \"name\" ILIKE '%park%'"
    },
    {
        "label": "Other Access Points",
        "icon": "generic_poi",
        "filter": None
    }
]

def generate_qml(icons_dir, output_qml, abs_prefix=None, symbol_size_mm=6.0):
    os.makedirs(icons_dir, exist_ok=True)
    for key, content in NPS_SVGS.items():
        with open(os.path.join(icons_dir, f"nps_{key}.svg"), "w", encoding="utf-8") as f:
            f.write(content.strip())

    qgis_elem = ET.Element("qgis", {
        "version": "3.28.0-Firenze",
        "styleCategories": "AllStyleCategories",
        "hasScaleBasedVisibilityFlag": "0",
        "minScale": "100000000",
        "maxScale": "0"
    })

    renderer = ET.SubElement(qgis_elem, "renderer-v2", {
        "type": "RuleBasedRenderer",
        "forceraster": "0",
        "referencescale": "-1"
    })

    root_rules = ET.SubElement(renderer, "rules", {"key": "{" + str(uuid.uuid4()) + "}"})
    symbols_elem = ET.SubElement(renderer, "symbols")

    for idx, rdef in enumerate(RULE_DEFINITIONS):
        rule_key = "{" + str(uuid.uuid4()) + "}"
        rule_attrs = {
            "key": rule_key,
            "symbol": str(idx),
            "label": rdef["label"]
        }
        if rdef["filter"]:
            rule_attrs["filter"] = rdef["filter"]

        ET.SubElement(root_rules, "rule", rule_attrs)

        sym_elem = ET.SubElement(symbols_elem, "symbol", {
            "name": str(idx),
            "type": "marker",
            "alpha": "1",
            "clip_to_extent": "1"
        })

        svg_filename = f"nps_{rdef['icon']}.svg"
        if abs_prefix:
            svg_path = os.path.join(abs_prefix, svg_filename)
        else:
            svg_path = os.path.abspath(os.path.join(icons_dir, svg_filename))

        layer_elem = ET.SubElement(sym_elem, "layer", {
            "class": "SvgMarker",
            "locked": "0",
            "pass": "0"
        })

        opt_elem = ET.SubElement(layer_elem, "Option", {"type": "Map"})
        
        props_map = {
            "name": svg_path,
            "size": str(symbol_size_mm),
            "size_unit": "MM",
            "outline_color": "255,255,255,255",
            "outline_width": "0.4",
            "outline_width_unit": "MM",
            "anchor_point": "1"
        }

        for k, v in props_map.items():
            ET.SubElement(opt_elem, "Option", {
                "name": k,
                "type": "QString",
                "value": v
            })
            ET.SubElement(layer_elem, "prop", {"k": k, "v": v})

    tree = ET.ElementTree(qgis_elem)
    ET.indent(tree, space="  ")
    os.makedirs(os.path.dirname(os.path.abspath(output_qml)), exist_ok=True)
    tree.write(output_qml, encoding="utf-8", xml_declaration=True)
    print(f"[✓] Generated QGIS 3.x Rule-Based QML: {output_qml}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--icons-dir", default="../data/icons/nps")
    parser.add_argument("--output-qml", default="../data/gpkg/GameLands_AccessPoints.qml")
    parser.add_argument("--abs-prefix", default=None)
    args = parser.parse_args()
    generate_qml(args.icons_dir, args.output_qml, args.abs_prefix)

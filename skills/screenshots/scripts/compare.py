#!/usr/bin/env python3
"""Lay each live App Store image next to the new captures that feed it, for a side-by-side check.

Usage: compare.py path/to/screenshots.json [--devices iphone,ipad]

For every reference image (reference/<device>/NN.png) this writes output/compare/<device>-NN.png: the
old composite on the left, then each new capture whose scenario lists NN under "references". Also
writes output/compare/<device>.png with every row stacked, for a quick overview. If reference/ is empty
(it is gitignored, so fresh checkouts have none), it first downloads the live set using appStoreId. Needs
Pillow.
"""
import argparse
import glob
import json
import os
import subprocess
import sys

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("compare.py needs Pillow: python3 -m pip install Pillow")

ROW_HEIGHT = 700
OVERVIEW_ROW_HEIGHT = 360
GAP = 16
LABEL_HEIGHT = 24


def scaled(path, height):
    image = Image.open(path).convert("RGB")
    return image.resize((round(image.width * height / image.height), height))


def build_row(entries, height):
    """entries: [(label, path)]. Returns one image with the pictures side by side and labelled."""
    tiles = [(label, scaled(path, height)) for label, path in entries]
    width = sum(tile.width for _, tile in tiles) + GAP * (len(tiles) - 1)
    row = Image.new("RGB", (width, height + LABEL_HEIGHT), "white")
    draw = ImageDraw.Draw(row)
    x = 0
    for label, tile in tiles:
        draw.text((x + 4, 6), label, fill="black")
        row.paste(tile, (x, LABEL_HEIGHT))
        x += tile.width + GAP
    return row


def stack(rows):
    width = max(row.width for row in rows)
    sheet = Image.new("RGB", (width, sum(row.height for row in rows) + GAP * (len(rows) - 1)), "white")
    y = 0
    for row in rows:
        sheet.paste(row, (0, y))
        y += row.height + GAP
    return sheet


def ensure_references(config, reference_dir, devices):
    """reference/ is gitignored, so a fresh checkout has no live set to compare against. Download it
    from the App Store listing (the config's appStoreId) when a device's folder is empty."""
    missing = [device for device in devices if not glob.glob(os.path.join(reference_dir, device, "*.png"))]
    if not missing:
        return
    if not config.get("appStoreId"):
        print(f"No live screenshots for {', '.join(missing)} in {reference_dir}, and no appStoreId in the "
              "config to download them; put them in reference/<device>/NN.png")
        return
    print(f"No live screenshots for {', '.join(missing)}; downloading the App Store set...", flush=True)
    fetch = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fetch_app_store_screenshots.py")
    subprocess.run([sys.executable, fetch, str(config["appStoreId"]), reference_dir], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("config")
    parser.add_argument("--devices", help="comma separated device keys (default: all)")
    args = parser.parse_args()

    base = os.path.dirname(os.path.abspath(args.config))
    with open(args.config) as handle:
        config = json.load(handle)
    paths = {"reference": "reference", "output": "output", **config.get("paths", {})}
    reference_dir = os.path.join(base, paths["reference"])
    output_dir = os.path.join(base, paths["output"])
    compare_dir = os.path.join(output_dir, "compare")
    os.makedirs(compare_dir, exist_ok=True)

    devices = args.devices.split(",") if args.devices else list(config["devices"])
    ensure_references(config, reference_dir, devices)
    for device in devices:
        captures = {}
        for path in glob.glob(os.path.join(output_dir, device, "*.png")):
            # Output files are named NN-<scenario>.png
            captures[os.path.basename(path).split("-", 1)[1][:-4]] = path

        overview_rows = []
        for reference in sorted(glob.glob(os.path.join(reference_dir, device, "*.png"))):
            number = os.path.splitext(os.path.basename(reference))[0]
            entries = [(f"live {device} {number}", reference)]
            for scenario in config["scenarios"]:
                if number in scenario.get("references", {}).get(device, []):
                    if scenario["name"] in captures:
                        entries.append((scenario["name"], captures[scenario["name"]]))
                    else:
                        print(f"  {device} {number}: no capture for '{scenario['name']}'")
            if len(entries) == 1:
                print(f"  {device} {number}: no scenario lists this reference (not regenerated)")
            build_row(entries, ROW_HEIGHT).save(os.path.join(compare_dir, f"{device}-{number}.png"))
            overview_rows.append(build_row(entries, OVERVIEW_ROW_HEIGHT))

        if overview_rows:
            stack(overview_rows).save(os.path.join(compare_dir, f"{device}.png"))
            print(f"{device}: {len(overview_rows)} comparison rows -> {compare_dir}")
        else:
            print(f"{device}: no reference images in {os.path.join(reference_dir, device)}")


if __name__ == "__main__":
    main()

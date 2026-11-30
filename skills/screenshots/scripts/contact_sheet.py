#!/usr/bin/env python3
"""Tile screenshots into one labelled contact sheet, so a whole set can be looked at in one image.

Usage: contact_sheet.py OUTPUT.png COLUMNS IMAGE [IMAGE ...] [--width 260]

Each image is scaled to the same tile width and labelled with its file name. Needs Pillow.
"""
import argparse
import os

from PIL import Image, ImageDraw

LABEL_HEIGHT = 22


def build_sheet(output, columns, paths, tile_width):
    tiles = []
    for path in paths:
        image = Image.open(path).convert("RGB")
        height = round(image.height * tile_width / image.width)
        tiles.append((os.path.basename(path), image.resize((tile_width, height))))

    cell_height = max(tile.height for _, tile in tiles) + LABEL_HEIGHT
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * tile_width, rows * cell_height), "white")
    draw = ImageDraw.Draw(sheet)
    for index, (label, tile) in enumerate(tiles):
        x = (index % columns) * tile_width
        y = (index // columns) * cell_height
        sheet.paste(tile, (x, y + LABEL_HEIGHT))
        draw.text((x + 4, y + 4), label, fill="black")
    sheet.save(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("output")
    parser.add_argument("columns", type=int)
    parser.add_argument("images", nargs="+")
    parser.add_argument("--width", type=int, default=260, help="tile width in pixels")
    args = parser.parse_args()
    build_sheet(args.output, args.columns, args.images, args.width)


if __name__ == "__main__":
    main()

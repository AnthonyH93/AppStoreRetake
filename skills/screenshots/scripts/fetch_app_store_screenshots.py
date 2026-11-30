#!/usr/bin/env python3
"""Download an app's live App Store screenshots (iPhone and iPad) at full resolution.

Usage: fetch_app_store_screenshots.py APP_ID OUTPUT_DIR [--country us]

Uses Apple's public iTunes lookup API, so it needs no App Store Connect credentials. Writes
OUTPUT_DIR/iphone/01.png..., OUTPUT_DIR/ipad/01.png... and OUTPUT_DIR/lookup.json.

These are the images as uploaded, which for most apps means marketing composites (captions,
backgrounds, device frames) with the raw app screens inside them. Standard library only.
"""
import argparse
import json
import os
import re
import urllib.request

LOOKUP_URL = "https://itunes.apple.com/lookup?id={app_id}&country={country}&entity=software"

# Lookup URLs point at small thumbnails ending in e.g. /320x480bb.jpg. Swapping that last path
# component for a large width asks the image CDN for a bigger render; it caps the result at the
# uploaded size, so this returns the original resolution in either orientation.
FULL_SIZE_COMPONENT = "/4000x0w.png"

DEVICE_KEYS = {"iphone": "screenshotUrls", "ipad": "ipadScreenshotUrls"}


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "screenshot-fetch"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("app_id", help="numeric App Store ID, e.g. the 1529225315 in apps.apple.com/app/id1529225315")
    parser.add_argument("output_dir")
    parser.add_argument("--country", default="us", help="storefront to read the listing from")
    args = parser.parse_args()

    lookup = json.loads(fetch(LOOKUP_URL.format(app_id=args.app_id, country=args.country)))
    if not lookup.get("results"):
        raise SystemExit(f"No App Store listing found for {args.app_id} in the '{args.country}' storefront")
    app = lookup["results"][0]

    os.makedirs(args.output_dir, exist_ok=True)
    with open(os.path.join(args.output_dir, "lookup.json"), "w") as handle:
        json.dump(lookup, handle, indent=2)

    print(f"{app['trackName']} {app['version']} ({args.country} storefront)")
    for device, key in DEVICE_KEYS.items():
        urls = app.get(key, [])
        if not urls:
            print(f"  {device}: none")
            continue
        device_dir = os.path.join(args.output_dir, device)
        os.makedirs(device_dir, exist_ok=True)
        for index, url in enumerate(urls, 1):
            full_size_url = re.sub(r"/[^/]+$", FULL_SIZE_COMPONENT, url)
            with open(os.path.join(device_dir, f"{index:02d}.png"), "wb") as handle:
                handle.write(fetch(full_size_url))
        print(f"  {device}: {len(urls)} screenshots -> {device_dir}")


if __name__ == "__main__":
    main()

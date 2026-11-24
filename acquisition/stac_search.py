"""HydroSnow AI — STAC search utilities.

Connects to Earth Search (or fallback) and discovers Sentinel-2 L2A
collections and items for a given AOI and date range.
"""
from __future__ import annotations

import os
from typing import Any

from pystac_client import Client


def get_stac_client(url: str) -> Client:
    """Return an open STAC client."""
    return Client.open(url)


def list_collections(client: Client) -> list[dict[str, str]]:
    """List all collection IDs and titles."""
    return [
        {"id": c.id, "title": getattr(c, "title", "") or ""}
        for c in client.get_collections()
    ]


def find_s2_l2a_collection(client: Client) -> str:
    """Auto-detect the Sentinel-2 L2A collection ID.

    Prefers sentinel-2-c1-l2a (Collection 1), then sentinel-2-l2a,
    then any other match.
    """
    preferred = ["sentinel-2-c1-l2a", "sentinel-2-l2a"]
    available = {c.id for c in client.get_collections()}
    for pref in preferred:
        if pref in available:
            return pref
    # Fallback: any S2 L2A
    for cid in available:
        if "sentinel-2" in cid.lower() and "l2a" in cid.lower():
            return cid
    raise RuntimeError("No Sentinel-2 L2A collection found")


def search_items(
    client: Client,
    collection: str,
    bbox: list[float],
    datetime_range: str,
    max_items: int = 200,
    query: dict[str, Any] | None = None,
) -> list:
    """Search STAC items and return them as a list."""
    search = client.search(
        collections=[collection],
        bbox=bbox,
        datetime=datetime_range,
        max_items=max_items,
        query=query or {},
    )
    items = list(search.items())
    return items


def get_item_metadata(item) -> dict[str, Any]:
    """Extract key metadata from a STAC item."""
    props = item.properties
    # Processing baseline
    baseline = props.get("s2:processing_baseline", "unknown")
    # Determine offset
    # Baselines >= 04.00 have a -1000 offset for reflectance bands
    offset = 0
    if baseline != "unknown":
        try:
            if float(baseline) >= 4.0:
                offset = -1000
        except (ValueError, TypeError):
            pass
    # Also check raster:bands metadata for offset
    # Earth Search provides offset as physical (e.g., -0.1) in raster:bands
    # We convert to integer DN offset: -0.1 / 0.0001 = -1000
    for asset_key, asset in item.assets.items():
        bands = asset.extra_fields.get("raster:bands", [])
        for band in bands:
            if "offset" in band:
                rb_offset = band["offset"]
                scale = band.get("scale", 0.0001)
                # Convert physical offset to DN offset
                if abs(rb_offset) < 10:  # Physical units (e.g., -0.1)
                    offset = int(round(rb_offset / scale))
                else:
                    offset = int(rb_offset)
                break
        if offset != 0:
            break

    # Extract MGRS tile — grid:code format is "MGRS-43SFR"
    mgrs_raw = props.get("grid:code", props.get("s2:mgrs_tile", ""))
    if isinstance(mgrs_raw, str) and mgrs_raw.startswith("MGRS-"):
        mgrs_tile = mgrs_raw[5:]  # Strip "MGRS-" prefix
    else:
        mgrs_tile = mgrs_raw

    # Relative orbit — try multiple properties
    rel_orbit = props.get("sat:relative_orbit",
                          props.get("s2:sequence", ""))
    # If not found, try to extract from s2:datatake_id or item ID
    if not rel_orbit:
        datatake = props.get("s2:datatake_id", "")
        if datatake:
            # Format: GS2B_20240319T053111_... orbit info not directly here
            pass
        # Use platform as grouping fallback
        rel_orbit = props.get("platform", "unknown")

    return {
        "id": item.id,
        "datetime": props.get("datetime", ""),
        "cloud_cover": props.get("eo:cloud_cover", None),
        "processing_baseline": baseline,
        "reflectance_offset": offset,
        "mgrs_tile": mgrs_tile,
        "relative_orbit": rel_orbit,
        "asset_keys": list(item.assets.keys()),
    }

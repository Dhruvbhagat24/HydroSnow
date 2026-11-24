"""HydroSnow AI — Scene selection and ranking.

Queries STAC for candidate scenes, groups by MGRS tile and relative orbit,
computes AOI-level cloud fraction from SCL metadata, and ranks candidates.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from acquisition.stac_search import (
    get_stac_client,
    find_s2_l2a_collection,
    search_items,
    get_item_metadata,
)


def build_candidate_table(
    stac_url: str,
    aois: dict[str, dict],
    date_range: str,
    max_cloud_cover: float = 30.0,
) -> pd.DataFrame:
    """Query STAC and build a table of candidate scenes across AOIs.

    Returns a DataFrame with columns:
        aoi_name, item_id, datetime, cloud_cover, processing_baseline,
        reflectance_offset, mgrs_tile, relative_orbit
    """
    client = get_stac_client(stac_url)
    collection = find_s2_l2a_collection(client)
    print(f"Using collection: {collection}")

    rows: list[dict[str, Any]] = []
    for aoi_key, aoi in aois.items():
        bbox = aoi["bbox"]
        items = search_items(
            client, collection, bbox, date_range, max_items=200,
        )
        # Filter by cloud cover client-side (more reliable than query param)
        items = [
            it for it in items
            if (it.properties.get("eo:cloud_cover", 100) or 100) <= max_cloud_cover
        ]
        print(f"  {aoi_key}: {len(items)} items (cloud < {max_cloud_cover}%)")
        for item in items:
            meta = get_item_metadata(item)
            meta["aoi_name"] = aoi_key
            rows.append(meta)

    df = pd.DataFrame(rows)
    if df.empty:
        print("WARNING: No scenes found for any AOI.")
        return df

    # Parse datetime
    df["datetime"] = pd.to_datetime(df["datetime"])
    df["date"] = df["datetime"].dt.date

    # Sort by cloud cover
    df = df.sort_values(["aoi_name", "cloud_cover"]).reset_index(drop=True)
    return df


def rank_candidates(
    df: pd.DataFrame,
    max_aoi_cloud: float = 0.15,
    min_dates: int = 2,
) -> pd.DataFrame:
    """Rank scene candidates.

    Group by (aoi, mgrs_tile, relative_orbit), filter by cloud fraction,
    and find groups with enough dates.
    """
    if df.empty:
        return df

    # Group
    grouped = df.groupby(["aoi_name", "mgrs_tile", "relative_orbit"])

    rankings: list[dict] = []
    for (aoi, tile, orbit), group in grouped:
        # Cloud fraction: use eo:cloud_cover as a proxy for AOI-level
        # (true AOI cloud fraction from SCL is computed after fetch)
        low_cloud = group[group["cloud_cover"] <= max_aoi_cloud * 100]
        n_dates = low_cloud["date"].nunique()
        rankings.append({
            "aoi_name": aoi,
            "mgrs_tile": tile,
            "relative_orbit": orbit,
            "total_scenes": len(group),
            "low_cloud_scenes": len(low_cloud),
            "n_low_cloud_dates": n_dates,
            "min_cloud": group["cloud_cover"].min(),
            "mean_cloud": group["cloud_cover"].mean(),
            "dates_available": sorted(low_cloud["date"].unique().tolist()),
            "viable": n_dates >= min_dates,
        })

    rank_df = pd.DataFrame(rankings)
    rank_df = rank_df.sort_values(
        ["viable", "n_low_cloud_dates", "min_cloud"],
        ascending=[False, False, True],
    ).reset_index(drop=True)
    return rank_df

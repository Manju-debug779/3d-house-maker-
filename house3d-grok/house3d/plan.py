from typing import Any


def fallback_plan(prompt: str, plot: dict[str, Any] | None = None) -> dict[str, Any]:
    p = plot or {}
    width = float(p.get("width_ft") or 30)
    depth = float(p.get("depth_ft") or 50)
    floors_count = int(p.get("floors") or 2)
    bhk = int(p.get("bhk") or 3)
    road = str(p.get("road_facing") or "East")
    cost_per_sqft = float(p.get("cost_per_sqft") or 2000)

    ground_rooms = [
        {"name": "Parking / Porch", "width_ft": 10, "depth_ft": 16, "x_ft": 0, "y_ft": 0},
        {"name": "Stairs", "width_ft": 5, "depth_ft": 10, "x_ft": 10, "y_ft": 0},
        {"name": "Living / Hall", "width_ft": 15, "depth_ft": 16, "x_ft": 15, "y_ft": 0},
        {"name": "Kitchen", "width_ft": 10, "depth_ft": 12, "x_ft": 0, "y_ft": 16},
        {"name": "Dining", "width_ft": 12, "depth_ft": 12, "x_ft": 10, "y_ft": 16},
        {"name": "Bedroom 1", "width_ft": 12, "depth_ft": 14, "x_ft": 0, "y_ft": 30},
    ]

    floors = [
        {
            "level": 0,
            "name": "Ground Floor",
            "height_ft": 10,
            "rooms": ground_rooms,
        }
    ]

    if floors_count >= 2:
        first_rooms = [
            {"name": "Stairs", "width_ft": 5, "depth_ft": 10, "x_ft": 10, "y_ft": 0},
            {"name": "Balcony", "width_ft": 15, "depth_ft": 6, "x_ft": 15, "y_ft": 0},
            {"name": "Family Lounge", "width_ft": 14, "depth_ft": 14, "x_ft": 15, "y_ft": 10},
            {"name": "Master Bedroom", "width_ft": 14, "depth_ft": 15, "x_ft": 0, "y_ft": 18},
        ]
        if bhk >= 3:
            first_rooms.append(
                {"name": "Bedroom 3", "width_ft": 13, "depth_ft": 14, "x_ft": 15, "y_ft": 26}
            )
        floors.append(
            {
                "level": 1,
                "name": "First Floor",
                "height_ft": 10,
                "rooms": first_rooms,
            }
        )

    built_area_sqft = width * depth * 0.72 * len(floors)
    return {
        "summary": prompt,
        "plot": {
            "width_ft": width,
            "depth_ft": depth,
            "road_facing": road,
        },
        "floors": floors,
        "estimated_area_sqft": round(built_area_sqft),
        "estimated_cost_inr": round(built_area_sqft * cost_per_sqft),
    }


def normalize_plan(raw: dict[str, Any] | None, plot: dict[str, Any] | None = None) -> dict[str, Any]:
    base = fallback_plan("", plot)
    if not isinstance(raw, dict):
        return base

    plot_in = raw.get("plot") if isinstance(raw.get("plot"), dict) else {}
    width = float(plot_in.get("width_ft") or base["plot"]["width_ft"])
    depth = float(plot_in.get("depth_ft") or base["plot"]["depth_ft"])
    road = str(plot_in.get("road_facing") or base["plot"]["road_facing"])

    floors_out = []
    raw_floors = raw.get("floors")
    if isinstance(raw_floors, list) and raw_floors:
        for idx, fl in enumerate(raw_floors):
            if not isinstance(fl, dict):
                continue
            rooms_out = []
            for rm in fl.get("rooms") or []:
                if not isinstance(rm, dict):
                    continue
                rooms_out.append(
                    {
                        "name": str(rm.get("name") or "Room"),
                        "width_ft": float(rm.get("width_ft") or 10),
                        "depth_ft": float(rm.get("depth_ft") or 10),
                        "x_ft": float(rm.get("x_ft") or 0),
                        "y_ft": float(rm.get("y_ft") or 0),
                    }
                )
            floors_out.append(
                {
                    "level": int(fl.get("level", idx)),
                    "name": str(fl.get("name") or f"Floor {idx + 1}"),
                    "height_ft": float(fl.get("height_ft") or 10),
                    "rooms": rooms_out or base["floors"][0]["rooms"],
                }
            )
    else:
        floors_out = base["floors"]

    cost_per_sqft = float((plot or {}).get("cost_per_sqft") or 2000)
    area = float(raw.get("estimated_area_sqft") or (width * depth * 0.72 * len(floors_out)))
    cost = float(raw.get("estimated_cost_inr") or (area * cost_per_sqft))

    return {
        "summary": str(raw.get("summary") or (plot or {}).get("prompt") or ""),
        "plot": {"width_ft": width, "depth_ft": depth, "road_facing": road},
        "floors": floors_out,
        "estimated_area_sqft": round(area),
        "estimated_cost_inr": round(cost),
    }

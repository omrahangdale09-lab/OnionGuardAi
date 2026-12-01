"""Parse onion image labels strictly from directory names. No invented labels."""

from pathlib import Path

CLASS_NAMES = [
    "bulb_healthy_red",
    "bulb_healthy_white",
    "bulb_unhealthy_red",
    "bulb_unhealthy_white",
    "leaf_healthy",
    "leaf_unhealthy",
]

CLASS_TO_INDEX = {name: i for i, name in enumerate(CLASS_NAMES)}


def parse_image_path(path: Path) -> dict:
    parts = [p.lower() for p in path.parts]
    joined = "/".join(parts)
    is_leaf = "1. leaves" in joined or "/leaves/" in joined or "leaves" in parts
    is_bulb = "2. bulb" in joined or "/bulb/" in joined or "bulb" in parts
    part = "leaf" if is_leaf else "bulb" if is_bulb else "unknown"

    healthy = "1. healthy" in joined or "/healthy/" in joined
    unhealthy = "2. unhealthy" in joined or "/unhealthy/" in joined
    health = "unhealthy" if unhealthy else "healthy" if healthy else "unknown"

    red = "red onion" in joined
    white = "white onion" in joined
    color = "red" if red else "white" if white else None

    single = "1. single" in joined
    multiple = "2. multiple" in joined
    composition = "single" if single else "multiple" if multiple else "unknown"

    class_name = None
    if part == "leaf" and health == "healthy":
        class_name = "leaf_healthy"
    elif part == "leaf" and health == "unhealthy":
        class_name = "leaf_unhealthy"
    elif part == "bulb" and health == "healthy" and color == "red":
        class_name = "bulb_healthy_red"
    elif part == "bulb" and health == "healthy" and color == "white":
        class_name = "bulb_healthy_white"
    elif part == "bulb" and health == "unhealthy" and color == "red":
        class_name = "bulb_unhealthy_red"
    elif part == "bulb" and health == "unhealthy" and color == "white":
        class_name = "bulb_unhealthy_white"

    return {
        "filename": path.name,
        "relative_path": str(path),
        "part": part,
        "health": health,
        "color": color,
        "composition": composition,
        "class_name": class_name,
        "is_defective_bulb": part == "bulb" and health == "unhealthy",
        "onion_id": path.stem,
    }

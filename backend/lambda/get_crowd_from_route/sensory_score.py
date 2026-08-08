from dataclasses import dataclass


@dataclass(frozen=True)
class SensoryScoreConfig:
    """Configurable thresholds for sensory score calculation.

    All values are documented in backend_local/logic_documentation.txt
    (section 5) and are safe to tune once real historical pedestrian-count
    distributions are available from LIVE_PEDESTRIAN_COUNT - no code changes
    required.
    """

    # Average pedestrian count (people/min) treated as "maximally crowded".
    # Counts at or above this normalise to a score of 100.
    max_reference_count: float = 50.0

    # Inclusive upper bound of the "Low" score band.
    low_max: float = 33.0

    # Inclusive upper bound of the "Medium" score band. Anything above this
    # is classified "High".
    medium_max: float = 66.0

    # Used when a route has no matched sensors (AC2). Deliberately set to
    # "Medium" rather than "Low" so a lack of data is never presented as a
    # confirmed-quiet route.
    default_score: float = 50.0
    default_label: str = "Medium"


DEFAULT_CONFIG = SensoryScoreConfig()

VALID_LABELS = ("Low", "Medium", "High")


def classify_score(score, config=DEFAULT_CONFIG):
    """Map a 0-100 sensory score to a Low/Medium/High label."""
    if score <= config.low_max:
        return "Low"
    if score <= config.medium_max:
        return "Medium"
    return "High"


def calculate_sensory_score(matched_sensors, config=DEFAULT_CONFIG):
    """Compute a deterministic 0-100 sensory score and label for a route.

    `matched_sensors` is a list of dicts, each expected to expose an
    `extrapolated_count` field (average pedestrians/min in the direction of
    travel). Missing or falsy counts are treated as 0.

    Returns a dict: {"score": float, "label": str, "sensor_count": int}.
    Never raises for an empty/None `matched_sensors` (AC2) - it falls back
    to `config.default_score` / `config.default_label`.
    """
    if not matched_sensors:
        return {
            "score": round(config.default_score, 2),
            "label": config.default_label,
            "sensor_count": 0,
        }

    counts = [s.get("extrapolated_count") or 0 for s in matched_sensors]
    avg_count = sum(counts) / len(counts)

    raw_score = (avg_count / config.max_reference_count) * 100
    score = max(0.0, min(100.0, raw_score))

    return {
        "score": round(score, 2),
        "label": classify_score(score, config),
        "sensor_count": len(matched_sensors),
    }

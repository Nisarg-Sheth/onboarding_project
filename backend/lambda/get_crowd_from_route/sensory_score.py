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

    # Distance weighting: each sensor's contribution to the average is
    # weighted by 1 / (distance_meters + distance_smoothing_meters). Smaller
    # smoothing values make weight fall off faster with distance; a sensor
    # right on the route (distance=0) always gets the maximum weight of
    # 1 / distance_smoothing_meters regardless of this value, so it never
    # divides by zero.
    distance_smoothing_meters: float = 10.0

    # How much the single loudest matched sensor (by raw extrapolated_count,
    # not distance-weighted - if it's a matched sensor at all, the route
    # passes within the match radius of it) pulls the score up, blended
    # against the distance-weighted average. 0 = pure average (old
    # behavior), 1 = score is driven entirely by the worst sensor.
    peak_weight: float = 0.3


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

    `matched_sensors` is a list of dicts, each expected to expose:
      - `extrapolated_count`: average pedestrians/min in the direction of
        travel. Missing or falsy counts are treated as 0.
      - `distance_meters`: how far the sensor is from the route. Missing
        counts as 0 (i.e. treated as right on the route / maximum weight).

    The score blends two signals:
      1. A distance-weighted average of extrapolated_count across all
         matched sensors (closer sensors count more).
      2. The single highest extrapolated_count among matched sensors (a
         "peak"), so one genuinely loud segment isn't diluted away by an
         otherwise-quiet average. Weighted in via `config.peak_weight`.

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
    distances = [s.get("distance_meters") or 0 for s in matched_sensors]
    weights = [1.0 / (d + config.distance_smoothing_meters) for d in distances]

    weighted_avg_count = sum(c * w for c, w in zip(counts, weights)) / sum(weights)
    peak_count = max(counts)

    blended_count = (
        (1 - config.peak_weight) * weighted_avg_count
        + config.peak_weight * peak_count
    )

    raw_score = (blended_count / config.max_reference_count) * 100
    score = max(0.0, min(100.0, raw_score))

    return {
        "score": round(score, 2),
        "label": classify_score(score, config),
        "sensor_count": len(matched_sensors),
    }

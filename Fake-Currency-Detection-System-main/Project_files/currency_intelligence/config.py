"""Central configuration for the currency visual-screening engine."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CVConfig:
    legacy_width: int = 1167
    legacy_height: int = 519
    minimum_width: int = 320
    minimum_height: int = 240
    maximum_pixels: int = 25_000_000
    orb_nfeatures: int = 700
    orb_scale_factor: float = 1.2
    orb_nlevels: int = 8
    orb_edge_threshold: int = 15
    homography_ransac_threshold: float = 5.0
    min_orb_matches: int = 4
    bleed_threshold: int = 130
    bleed_min_count: float = 4.7
    bleed_max_count: float = 5.6
    number_panel_threshold_start: int = 95
    number_panel_threshold_end: int = 155
    number_panel_threshold_step: int = 5
    number_panel_min_area: int = 150
    number_panel_min_height: int = 17
    number_panel_bottom_margin: int = 40
    likely_match_feature_count: int = 9

    ssim_minimums: tuple[float, ...] = (
        0.40,
        0.40,
        0.50,
        0.40,
        0.50,
        0.45,
        0.50,
    )
    maximum_ssim_override: float = 0.79

    search_areas: tuple[tuple[int, int, int, int], ...] = (
        (200, 300, 200, 370),
        (1050, 1500, 300, 450),
        (100, 450, 20, 120),
        (690, 1050, 20, 120),
        (820, 1050, 350, 430),
        (700, 810, 330, 430),
        (400, 650, 0, 100),
    )
    feature_area_limits: tuple[tuple[int, int], ...] = (
        (12000, 17000),
        (10000, 18000),
        (20000, 30000),
        (24000, 36000),
        (15000, 25000),
        (7000, 13000),
        (11000, 18000),
    )
    left_bleed_crop: tuple[int, int, int, int] = (12, 120, 35, 240)
    right_bleed_crop: tuple[int, int, int, int] = (1135, 120, 1155, 260)
    number_panel_crop: tuple[int, int, int, int] = (700, 410, 1080, 500)


DEFAULT_CONFIG = CVConfig()


def default_template_root(project_file_root: Path | None = None) -> Path:
    if project_file_root is None:
        project_file_root = Path(__file__).resolve().parents[1]
    return project_file_root / "Dataset" / "500_Features Dataset"

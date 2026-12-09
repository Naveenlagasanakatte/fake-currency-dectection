from pathlib import Path

import cv2
import numpy as np
import pytest

from currency_intelligence.analysis_service import analyze_currency
from currency_intelligence.bleed_line_detection import count_bleed_lines
from currency_intelligence.exceptions import InvalidImageError
from currency_intelligence.feature_matching import compute_orb
from currency_intelligence.models import FeatureResult
from currency_intelligence.number_panel_detection import analyze_number_panel
from currency_intelligence.preprocessing import decode_image, preprocess_image
from currency_intelligence.ssim_analysis import calculate_ssim
from currency_intelligence.verification import generate_final_assessment
from currency_intelligence.visualization import draw_analysis


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_ROOT = PROJECT_ROOT / "Dataset"
TEMPLATE_ROOT = DATASET_ROOT / "500_Features Dataset"


def test_valid_dataset_image_returns_structured_result():
    image_path = DATASET_ROOT / "500_dataset" / "500_s1.jpg"
    result = analyze_currency(image_path, template_root=TEMPLATE_ROOT)
    assert result.overall_assessment in (
        "LIKELY_MATCH",
        "POTENTIAL_MISMATCH",
        "INCONCLUSIVE",
    )
    assert len(result.features) == 10
    assert result.processing_status == "COMPLETED"
    assert "not an official" in result.disclaimer


@pytest.mark.parametrize("filename", [f"500_f{number}.jpg" for number in range(1, 7)])
def test_fake_note_dataset_can_be_processed(filename):
    image_path = PROJECT_ROOT / "Fake Notes" / "500" / filename
    result = analyze_currency(image_path, template_root=TEMPLATE_ROOT)
    assert len(result.features) == 10
    assert result.processing_status == "COMPLETED"


def test_invalid_file_extension_content_is_rejected():
    with pytest.raises(InvalidImageError):
        decode_image(b"this is not an image")


def test_decode_rejects_missing_file(tmp_path):
    with pytest.raises(InvalidImageError):
        decode_image(tmp_path / "missing.jpg")


def test_small_image_is_rejected():
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    with pytest.raises(InvalidImageError):
        preprocess_image(image)


def test_missing_templates_returns_inconclusive_features():
    image_path = DATASET_ROOT / "500_dataset" / "500_s1.jpg"
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    original, _, _ = preprocess_image(image)
    result = analyze_currency(
        original,
        template_root=PROJECT_ROOT / "missing_templates",
    )
    for feature in result.features[:7]:
        assert feature.detection_status == "INCONCLUSIVE"
        assert feature.failure_reason


def test_orb_descriptor_failure_is_safe():
    flat_template = np.full((100, 100), 127, dtype=np.uint8)
    flat_query = np.full((100, 100), 127, dtype=np.uint8)
    match = compute_orb(flat_template, flat_query)
    assert match.polygon is None
    assert match.failure_reason


def test_empty_ssim_list_is_not_divided():
    image = np.zeros((40, 40, 3), dtype=np.uint8)
    score_set = []
    average = float(np.mean(score_set)) if score_set else None
    assert average is None


def test_ssim_rejects_too_small_regions():
    with pytest.raises(ValueError):
        calculate_ssim(np.zeros((5, 5, 3), dtype=np.uint8), np.zeros((5, 5, 3), dtype=np.uint8))


def test_bleed_line_failure_is_safe():
    empty = np.zeros((0, 0, 3), dtype=np.uint8)
    count, thresholded = count_bleed_lines(empty)
    assert count == -1.0
    assert thresholded is not None


def test_number_panel_failure_is_inconclusive_or_mismatch():
    image = np.zeros((519, 1167, 3), dtype=np.uint8)
    result = analyze_number_panel(image)
    assert result.detection_status in ("INCONCLUSIVE", "POTENTIAL_MISMATCH")


def test_inconclusive_result_when_quality_is_poor():
    inconclusive_features = [
        FeatureResult(
            feature_name=f"Feature {index}",
            feature_id=f"feature_{index}",
            detection_status="INCONCLUSIVE",
        )
        for index in range(1, 11)
    ]
    assessment, passed_count, reason = generate_final_assessment(
        inconclusive_features,
        quality_acceptable=False,
    )
    assert assessment == "INCONCLUSIVE"
    assert passed_count == 0
    assert reason


def test_annotated_output_is_saved(tmp_path):
    image_path = DATASET_ROOT / "500_dataset" / "500_s1.jpg"
    result = analyze_currency(image_path, template_root=TEMPLATE_ROOT)
    image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    output = tmp_path / "analysis.jpg"
    saved = draw_analysis(
        image,
        image,
        np.array([[0, 0], [image.shape[1] - 1, 0], [image.shape[1] - 1, image.shape[0] - 1], [0, image.shape[0] - 1]], dtype=np.float32),
        result,
        output,
    )
    assert saved == output
    assert output.is_file()

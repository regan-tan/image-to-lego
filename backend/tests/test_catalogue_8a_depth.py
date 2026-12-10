from types import SimpleNamespace

import numpy as np

from scripts.run_catalogue_milestone_8a import compare


def test_depth_comparison_separates_silhouette_and_common_rays():
    source = SimpleNamespace(
        visible=np.array([[True, True, False, True]]),
        depth=np.array([[2.0, 3.0, np.inf, 7.0]]),
    )
    result = SimpleNamespace(
        visible=np.array([[True, False, True, True]]),
        depth=np.array([[4.0, np.inf, 5.0, 6.0]]),
    )
    assert compare(source, result) == {
        "commonRays": 2,
        "missingRays": 1,
        "excessRays": 1,
        "commonMeanAbsoluteDepthMm": 1.5,
        "commonReconstructionFartherRays": 1,
        "commonReconstructionNearerRays": 1,
    }

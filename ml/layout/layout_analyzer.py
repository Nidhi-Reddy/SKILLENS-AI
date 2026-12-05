from typing import List, Dict, Any
from backend.models.schemas import TokenLocation

class LayoutAnalyzer:
    """Normalizes page spatial tokens and computes bounding boxes."""
    
    @staticmethod
    def normalize_box(x0: float, y0: float, x1: float, y1: float, page_width: float, page_height: float) -> Dict[str, float]:
        if page_width <= 0: page_width = 1.0
        if page_height <= 0: page_height = 1.0
        return {
            "x": max(0.0, min(1.0, x0 / page_width)),
            "y": max(0.0, min(1.0, y0 / page_height)),
            "width": max(0.0, min(1.0, (x1 - x0) / page_width)),
            "height": max(0.0, min(1.0, (y1 - y0) / page_height))
        }

    @staticmethod
    def construct_token(text: str, page: int, box: Dict[str, float], confidence: float = 0.95) -> TokenLocation:
        return TokenLocation(
            text=text,
            page=page,
            x=round(box["x"], 4),
            y=round(box["y"], 4),
            width=round(box["width"], 4),
            height=round(box["height"], 4),
            confidence=confidence
        )

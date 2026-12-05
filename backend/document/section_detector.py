from typing import List
from backend.models.schemas import SectionBlock, TokenLocation
from ml.extraction import resume_structure as rs


class SectionDetector:
    """Classifies resume lines into canonical sections (summary, education, experience, projects, skills, ...)."""

    @staticmethod
    def detect_sections(full_text: str, tokens: List[TokenLocation] = []) -> List[SectionBlock]:
        buckets = {}
        for sec, line in rs.label_lines(full_text):
            buckets.setdefault(sec, []).append(line)
        blocks = []
        for sec, lines in buckets.items():
            content = "\n".join(lines)
            blocks.append(SectionBlock(section_name=sec, content=content, tokens=[]))
        return blocks

import uuid
from typing import List, Dict, Any
from backend.models.schemas import InformationValueQuestion, GapItem

QUESTION_BANK: Dict[str, List[Dict[str, Any]]] = {
    "Python": [
        {
            "text": "How do you manage memory and handle concurrency (GIL, asyncio, multiprocessing) in high-throughput Python backend microservices?",
            "reliability": 0.90,
            "expected_unc_red": 0.40
        },
        {
            "text": "Explain how Python decorators, context managers, and generators work under the hood with bytecode execution.",
            "reliability": 0.85,
            "expected_unc_red": 0.35
        }
    ],
    "React": [
        {
            "text": "Explain how React's Fiber reconciler schedules state updates and how you optimize large component tree re-renders using memoization.",
            "reliability": 0.90,
            "expected_unc_red": 0.40
        },
        {
            "text": "How do you structure global state, custom hooks, and side-effects in enterprise React applications?",
            "reliability": 0.85,
            "expected_unc_red": 0.35
        }
    ],
    "PyTorch": [
        {
            "text": "How do autograd computation graphs operate during backpropagation in PyTorch, and how do you handle custom backward gradients?",
            "reliability": 0.92,
            "expected_unc_red": 0.45
        },
        {
            "text": "Describe your experience optimizing PyTorch models using mixed-precision (AMP), torch.compile, and multi-GPU DDP training.",
            "reliability": 0.88,
            "expected_unc_red": 0.40
        }
    ],
    "PostgreSQL": [
        {
            "text": "How do MVCC, WAL logs, and B-Tree indexing work in PostgreSQL, and how do you debug query performance using EXPLAIN ANALYZE?",
            "reliability": 0.91,
            "expected_unc_red": 0.42
        }
    ],
    "Docker": [
        {
            "text": "How do multi-stage Docker builds reduce image layer footprints, and how do cgroups and namespaces isolate containers?",
            "reliability": 0.88,
            "expected_unc_red": 0.38
        }
    ],
    "System Design": [
        {
            "text": "Walk me through designing a resilient distributed caching and rate-limiting system for 100,000 requests per second.",
            "reliability": 0.95,
            "expected_unc_red": 0.50
        }
    ]
}

DEFAULT_QUESTIONS = [
    {
        "text": "Can you detail a complex real-world project where you designed and deployed {target_skill} to production?",
        "reliability": 0.80,
        "expected_unc_red": 0.30
    },
    {
        "text": "What core trade-offs, architecture decisions, and edge-cases have you encountered when using {target_skill}?",
        "reliability": 0.82,
        "expected_unc_red": 0.32
    }
]

class InformationValueEngine:
    """Calculates Information-Value scores for interview questions and selects the optimal question."""

    @staticmethod
    def select_best_question(
        target_skill: str,
        gap: GapItem
    ) -> InformationValueQuestion:
        # Retrieve candidate questions
        raw_questions = QUESTION_BANK.get(target_skill, [])
        if not raw_questions:
            # Fallback format
            raw_questions = [
                {
                    "text": q["text"].format(target_skill=target_skill),
                    "reliability": q["reliability"],
                    "expected_unc_red": q["expected_unc_red"]
                } for q in DEFAULT_QUESTIONS
            ]

        best_q = None
        highest_score = -1.0

        for q in raw_questions:
            exp_unc_red = q["expected_unc_red"]
            reliability = q["reliability"]
            
            # Information Value Math:
            # IV(Q) = ExpUncertaintyReduction * JobImportance * GapSeverity * Reliability
            iv_score = exp_unc_red * gap.importance * gap.gap_severity * reliability
            iv_score = round(iv_score, 4)

            if iv_score > highest_score:
                highest_score = iv_score
                reason = (
                    f"Selected highest IV question (IV: {iv_score:.4f}). Reduces uncertainty by {exp_unc_red*100:.0f}% "
                    f"on critical skill '{target_skill}' (Severity: {gap.gap_severity:.2f})."
                )
                best_q = InformationValueQuestion(
                    question_id=f"q_{uuid.uuid4().hex[:6]}",
                    target_skill=target_skill,
                    question_text=q["text"],
                    expected_uncertainty_reduction=exp_unc_red,
                    info_value_score=iv_score,
                    reasoning=reason
                )

        return best_q

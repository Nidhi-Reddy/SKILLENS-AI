# Technical Mechanism Traceability Matrix - SkillLens AI

**Platform:** SkillLens AI  
**Document Purpose:** Engineering Traceability & Core Algorithmic Architecture  
**Date:** September 2026  

---

## Technical Mechanisms & Implementation Mapping

### 1. Multimodal Resume Evidence & Provenance Tracking
- **Input:** PDF, DOCX, PNG, JPG, JPEG documents.
- **Processing:** Spatial bounding box extraction $(x, y, w, h)$, word-level token coordinates, and provenance items linking extracted capabilities to source snippets.
- **Data Structures:** `TokenLocation`, `EvidenceItem(source_type, page, bounding_box, confidence, verification_status)`.
- **Implementation:** [`backend/document/parser.py`](file:///c:/Users/cheem/Desktop/SOFTWARE%20METRICES/backend/document/parser.py), [`backend/evidence/provenance.py`](file:///c:/Users/cheem/Desktop/SOFTWARE%20METRICES/backend/evidence/provenance.py)

---

### 2. Dynamic Candidate Capability State & Transition Audit Log
- **Processing:** Tracks candidate capability state vectors ($P(\text{Possession})$, $\theta(\text{Proficiency})$, Uncertainty $U$). Persists full state transition history (`CandidateStateHistoryDB`) recording old state, new state, trigger evidence ID, reason, and version.
- **Data Structures:** `CandidateStateDB`, `CandidateStateHistoryDB`.
- **Implementation:** [`backend/algorithms/candidate_state/capability_state.py`](file:///c:/Users/cheem/Desktop/SOFTWARE%20METRICES/backend/algorithms/candidate_state/capability_state.py)

---

### 3. Contradiction Detection & Conflicted State Resolution
- **Processing:** Detects discrepancy between written resume claims ($\ge 0.8$) and interview response performance ($< 0.25$). Marks skill state `CONTRADICTED`, increases uncertainty, and applies confidence penalty.
- **Implementation:** [`backend/algorithms/interview/confidence_update.py`](file:///c:/Users/cheem/Desktop/SOFTWARE%20METRICES/backend/algorithms/interview/confidence_update.py)

---

### 4. Ranking Sensitivity Engine (RSE)
- **Processing:** Simulates upper/lower capability state variations ($\theta \pm 0.25$) for uncertain candidate skills to measure rank movement and compute Ranking Sensitivity Score (RSS):
  $$\text{RSS}(\text{skill}) = \text{RankMovement} \times I_{\text{job}} \times U_{\text{candidate}} \times \text{Reliability}$$
- **Implementation:** [`backend/algorithms/ranking/sensitivity.py`](file:///c:/Users/cheem/Desktop/SOFTWARE%20METRICES/backend/algorithms/ranking/sensitivity.py)

---

### 5. Information-Value Targeted Evidence Acquisition & Adaptive Interview
- **Processing:** Selects interview questions maximizing Information Value $IV(Q)$:
  $$IV(Q) = \Delta U(Q) \times I_{\text{job}} \times \text{Gap Severity} \times \text{Reliability}(Q)$$
- **Implementation:** [`backend/algorithms/interview/info_value.py`](file:///c:/Users/cheem/Desktop/SOFTWARE%20METRICES/backend/algorithms/interview/info_value.py)

---

### 6. Anti-Overlap Question Leakage Protection
- **Processing:** Enforces semantic similarity checks against company recruiter private assessment questions; blocks candidate practice questions if similarity $> 0.65$.
- **Implementation:** [`backend/algorithms/interview/anti_overlap.py`](file:///c:/Users/cheem/Desktop/SOFTWARE%20METRICES/backend/algorithms/interview/anti_overlap.py)

---

### 7. SkillLens Academy Learning Evidence Generation
- **Processing:** Candidate completion of prerequisite quizzes generates a new evidence source type: `LEARNING_ASSESSMENT`, dynamically upgrading capability state vectors.
- **Implementation:** [`backend/algorithms/academy/academy_engine.py`](file:///c:/Users/cheem/Desktop/SOFTWARE%20METRICES/backend/algorithms/academy/academy_engine.py)

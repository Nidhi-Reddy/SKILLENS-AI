from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime

class TokenLocation(BaseModel):
    text: str
    page: int
    x: float
    y: float
    width: float
    height: float
    confidence: float = 1.0

class EvidenceItem(BaseModel):
    id: str
    candidate_id: str
    skill_name: str
    source_type: str  # RESUME_TEXT, PROJECT, EXPERIENCE, CERTIFICATION, EDUCATION, INTERVIEW, INFERRED, GRAPH
    source_text: str
    page: Optional[int] = 1
    bounding_box: Optional[Dict[str, float]] = None
    confidence: float = 0.8
    model_version: str = "v1.0"
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    verification_status: str = "UNVERIFIED"

class SectionBlock(BaseModel):
    section_name: str  # summary, education, experience, projects, skills, certifications, publications, achievements, languages, contact
    content: str
    tokens: List[TokenLocation] = []

class SkillItem(BaseModel):
    name: str
    category: Optional[str] = "General"
    proficiency: float = 0.5
    years_experience: Optional[float] = 1.0
    evidence_snippets: List[str] = []

class CanonicalResume(BaseModel):
    candidate_id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    summary: Optional[str] = None
    education: List[Dict[str, Any]] = []
    experience: List[Dict[str, Any]] = []
    projects: List[Dict[str, Any]] = []
    skills: List[SkillItem] = []
    certifications: List[Dict[str, Any]] = []
    languages: List[str] = []
    sections: List[SectionBlock] = []
    evidences: List[EvidenceItem] = []
    links: Dict[str, Optional[str]] = {}
    total_experience_years: float = 0.0
    parse_meta: Dict[str, Any] = {}

class JobRequirementSkill(BaseModel):
    name: str
    importance: float = 1.0  # 0.0 to 1.0
    minimum_proficiency: float = 0.5
    is_required: bool = True
    category: str = "Technical"
    prerequisites: List[str] = []

class CanonicalJob(BaseModel):
    id: str
    title: str
    department: Optional[str] = "Engineering"
    company: Optional[str] = "TechCorp"
    raw_description: str
    required_skills: List[JobRequirementSkill] = []
    preferred_skills: List[JobRequirementSkill] = []
    experience_years: float = 2.0
    education_level: Optional[str] = "Bachelor"

class SkillNodeSchema(BaseModel):
    id: str
    name: str
    category: str
    node_type: str  # DOMAIN, CATEGORY, SKILL, SUBSKILL, TOOL, PRIMITIVE
    description: Optional[str] = ""

class SkillEdgeSchema(BaseModel):
    source_id: str
    target_id: str
    edge_type: str  # SUBSKILL_OF, REQUIRES, PREREQUISITE_OF, RELATED_TO, ALTERNATIVE_TO, EVIDENCE_FOR
    weight: float = 1.0

class CapabilityStateSchema(BaseModel):
    candidate_id: str
    skill_name: str
    possession_probability: float
    proficiency: float
    evidence_strength: float
    uncertainty: float
    verification_status: str  # UNVERIFIED, VERIFIED, CONTRADICTED, PARTIAL
    requirement_relevance: float

class VerifierResult(BaseModel):
    candidate_skill: str
    job_skill: str
    verdict: str  # ACCEPT, PARTIAL, DECOMPOSE, REWRITE, REJECT
    score: float
    reason: str
    graph_distance: int = 1

class GapItem(BaseModel):
    skill_name: str
    importance: float
    deficit: float
    uncertainty: float
    dependency_criticality: float
    gap_severity: float
    severity_label: str  # LOW, MEDIUM, HIGH, CRITICAL

class MissingTarget(BaseModel):
    missing_target: str
    priority: float
    reason: str
    supporting_evidence: List[str] = []

class InformationValueQuestion(BaseModel):
    question_id: str
    target_skill: str
    question_text: str
    expected_uncertainty_reduction: float
    info_value_score: float
    reasoning: str

class ConfidenceUpdateLog(BaseModel):
    candidate_id: str
    skill_name: str
    before_possession: float
    after_possession: float
    before_proficiency: float
    after_proficiency: float
    before_uncertainty: float
    after_uncertainty: float
    evidence_source: str
    verification_status: str
    conflict_detected: bool = False
    conflict_reason: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

class CandidateRanking(BaseModel):
    candidate_id: str
    candidate_name: str
    fit_score: float
    job_match: float
    skill_confidence: float
    critical_coverage: float
    experience_relevance: float
    evidence_strength: float
    interview_validation: float
    gap_penalty: float
    explanation: str

class LearningStep(BaseModel):
    step_number: int
    skill_name: str
    level: str
    prerequisites: List[str]
    resource_title: str
    resource_url: str
    estimated_hours: int

class LearningRoadmap(BaseModel):
    candidate_id: str
    target_job: str
    steps: List[LearningStep]
    total_hours: int

class SkillVoidCoord(BaseModel):
    skill_name: str
    x: float
    y: float
    possession_status: str  # STRONG, WEAK, MISSING, UNVERIFIED
    gap_severity: float

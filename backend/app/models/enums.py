from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    SECURITY_OFFICER = "security_officer"
    EMPLOYEE = "employee"


class RiskCategory(StrEnum):
    BACKUP = "backup"
    ACCESS_MFA = "access_mfa"
    PATCHING = "patching"
    ENDPOINT = "endpoint"
    INCIDENT_RESPONSE = "incident_response"
    AWARENESS = "awareness"


class AssessmentType(StrEnum):
    ORGANISATION = "organisation"
    AWARENESS = "awareness"


class AssessmentStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    COMPLETED = "completed"


class AnswerValue(StrEnum):
    YES = "yes"
    PARTIAL = "partial"
    NO = "no"
    NOT_SURE = "not_sure"
    CORRECT = "correct"
    WRONG = "wrong"


class RiskLevel(StrEnum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class PriorityLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecommendationStatus(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class IncidentStatus(StrEnum):
    OPEN = "open"
    CONTAINED = "contained"
    RECOVERING = "recovering"
    RESOLVED = "resolved"

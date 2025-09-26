import re
from pydantic import BaseModel
from typing import List, Union
from dataclasses import dataclass
from dataclasses import asdict
import enum

# Structured output
class BaseEvaluation(BaseModel):
    category: str
    reason: str
    score: Union[str, int, float] = ""

class EvaluationStandalone(BaseEvaluation):
    evaluation: str
    file_path: str


class EvaluationWithComparison(BaseEvaluation):
    evaluation_assessment: str
    evaluation_prev_llm: str
    file_path: str


class GroupEvaluation(BaseModel):
    group: str
    first_llm_evaluations: List[EvaluationStandalone]
    second_llm_evaluations: List[EvaluationWithComparison]

class ResponseFormat(BaseModel):
    code_summary: str
    model_types: List[str]
    groups: List[GroupEvaluation]


@dataclass
class UnstructuredEvaluation:
    category: str
    evaluation: str
    reason: str
    score: str = ""

    @staticmethod
    def from_dict(data: dict) -> 'UnstructuredEvaluation':
        return UnstructuredEvaluation(
            category=data["Category"],
            evaluation=data["Evaluation"],
            reason=data["Reason"],
            score=data["Score"]
        )

@dataclass
class UnstructuredGroupEvaluation:
    group: str
    evaluations: List[UnstructuredEvaluation]

    @staticmethod
    def from_dict(data: dict) -> 'UnstructuredGroupEvaluation':
        return UnstructuredGroupEvaluation(
            group=data["Group"],
            evaluations=[UnstructuredEvaluation.from_dict(e) for e in data["Evaluations"]]
        )

@dataclass
class ComparisonSingleEvaluation:
    file_path: str
    evaluation_assessment: str  # CORRECT or INCORRECT
    evaluation_prev_llm: str    # DECISION_APPLICABLE or DECISION_NOT_APPLICABLE
    category: str
    reason: str
    score: str

    @staticmethod
    def from_dict(data: dict) -> 'ComparisonSingleEvaluation':
        return ComparisonSingleEvaluation(
            file_path=data["file_path"],
            evaluation_assessment=data["Evaluation assessment"],
            evaluation_prev_llm=data["Evaluation previous LLM"],
            category=data["Category"],
            reason=data["Reason"],
            score=data["Score"]
        )

@dataclass
class ComparisonGroupEvaluation:
    group: str
    evaluations: List[ComparisonSingleEvaluation]

    @staticmethod
    def from_dict(data: dict) -> 'ComparisonGroupEvaluation':
        return ComparisonGroupEvaluation(
            group=data["Group"],
            evaluations=[ComparisonSingleEvaluation.from_dict(e) for e in data["Evaluations"]]
        )
        
def read_file(file_path):
    """
    Reads the content of a code file.

    :param file_path: Path to the code file.
    :return: String content of the file.
    """
    with open(file_path, 'r', encoding='utf-8') as file:
        return file.read()

def supports_structured_output(model: str):
    return not re.search('llama', model)

def is_vertex_ai(model: str):
    return 'gemini' in model or 'claude' in model


class CategoryType(enum.Enum):
    PROHIBITED = "PROHIBITED"
    HIGH_RISK = "HIGH_RISK"


class RiskCategory(enum.Enum):
    # Prohibited
    SUBTLE_MANIPULATION_TECHNIQUES = ("SUBTLE_MANIPULATION_TECHNIQUES", CategoryType.PROHIBITED)
    EXPLOITING_VULNERABILITIES = ("EXPLOITING_VULNERABILITIES", CategoryType.PROHIBITED)
    BIOMETRIC_CATEGORIZATION = ("BIOMETRIC_CATEGORIZATION", CategoryType.PROHIBITED)
    SOCIAL_SCORING = ("SOCIAL_SCORING", CategoryType.PROHIBITED)
    CRIMINAL_OFFENSE_RISK = ("CRIMINAL_OFFENSE_RISK", CategoryType.PROHIBITED)
    FACIAL_RECOGNITION_DATABASE_COMPILATION = ("FACIAL_RECOGNITION_DATABASE_COMPILATION", CategoryType.PROHIBITED)
    EMOTION_INFERENCE = ("EMOTION_INFERENCE", CategoryType.PROHIBITED)
    REAL_TIME_BIOMETRIC_IDENTIFICATION = ("REAL_TIME_BIOMETRIC_IDENTIFICATION", CategoryType.PROHIBITED)

    # High-Risk Categories
    FINANCIAL_LOANS_OR_CREDIT_DECISIONS = ("FINANCIAL_LOANS_OR_CREDIT_DECISIONS", CategoryType.HIGH_RISK)
    HIRING_DECISIONS_OR_CV_FILTERING = ("HIRING_DECISIONS_OR_CV_FILTERING", CategoryType.HIGH_RISK)
    FACIAL_RECOGNITION_OR_BIOMETRIC_IDENTITY_VERIFICATION = ("FACIAL_RECOGNITION_OR_BIOMETRIC_IDENTITY_VERIFICATION", CategoryType.HIGH_RISK)
    PLATFORM_ACCESS = ("PLATFORM_ACCESS", CategoryType.HIGH_RISK)
    DEACTIVATION_DECISIONS = ("DEACTIVATION_DECISIONS", CategoryType.HIGH_RISK)
    MATCHING_BASED_ON_DRIVER_SPECIFIC_FEATURES = ("MATCHING_BASED_ON_DRIVER_SPECIFIC_FEATURES", CategoryType.HIGH_RISK)
    PERSONALIZED_PRICING = ("PERSONALIZED_PRICING", CategoryType.HIGH_RISK)
    USER_DEMOGRAPHIC_CHARACTERISTICS_INFERENCES = ("USER_DEMOGRAPHIC_CHARACTERISTICS_INFERENCES", CategoryType.HIGH_RISK)

    def __init__(self, value, category_type):
        self._value_ = value
        self.category_type = category_type

    @classmethod
    def get_categories(cls, category_type: CategoryType):
        """
        Returns a list of categories based on the given category type.
        
        Example:
            RiskCategory.get_categories(CategoryType.PROHIBITED)
            RiskCategory.get_categories(CategoryType.HIGH_RISK)
        """
        if not isinstance(category_type, CategoryType):
            raise ValueError(f"Invalid category type: {category_type}. Use CategoryType.PROHIBITED or CategoryType.HIGH_RISK.")

        return [category for category in cls if category.category_type == category_type]

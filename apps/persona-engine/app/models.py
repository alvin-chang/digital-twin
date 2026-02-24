"""
Persona schema models for validation and serialization.
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class PunctuationStyle(str, Enum):
    HEAVY = "heavy"
    MODERATE = "moderate"
    MINIMAL = "minimal"


class EmojiUsage(str, Enum):
    NONE = "none"
    SPARSE = "sparse"
    MODERATE = "moderate"
    HEAVY = "heavy"


class CapitalizationStyle(str, Enum):
    STANDARD = "standard"
    LOWERCASE = "lowercase"
    MIXED = "mixed"
    EMPHATIC = "emphatic"


class TechnicalLevel(str, Enum):
    LAYMAN = "layman"
    CONVERSATIONAL = "conversational"
    EXPERT = "expert"
    ACADEMIC = "academic"


class SlangUsage(str, Enum):
    NONE = "none"
    MINIMAL = "minimal"
    MODERATE = "moderate"
    HEAVY = "heavy"


class BaselineMood(str, Enum):
    NEUTRAL = "neutral"
    CHEERFUL = "cheerful"
    SERIOUS = "serious"
    PLAYFUL = "playful"


class EmotionalRange(str, Enum):
    NARROW = "narrow"
    MODERATE = "moderate"
    WIDE = "wide"


class HumorStyle(str, Enum):
    DRY = "dry"
    WITTY = "witty"
    SLAPSTICK = "slapstick"
    SARCASTIC = "sarcastic"
    WHOLESOME = "wholesome"
    DARK = "dark"
    NONE = "none"


class ListeningStyle(str, Enum):
    ACTIVE = "active"
    REFLECTIVE = "reflective"
    SOLUTION_FOCUSED = "solution-focused"


class QuestionAsking(str, Enum):
    FREQUENT = "frequent"
    MODERATE = "moderate"
    MINIMAL = "minimal"


class ConflictHandling(str, Enum):
    AVOIDANT = "avoidant"
    DIPLOMATIC = "diplomatic"
    DIRECT = "direct"


class AdviceGiving(str, Enum):
    UNSOLICITED = "unsolicited"
    WHEN_ASKED = "when_asked"
    RELUCTANT = "reluctant"


class SentenceLength(BaseModel):
    avg: float = Field(..., ge=1)
    min: int = Field(..., ge=1)
    max: int = Field(..., ge=1)

    @field_validator('max')
    @classmethod
    def max_must_be_greater(cls, v, info):
        if 'min' in info.data and v < info.data['min']:
            raise ValueError('max must be greater than min')
        return v


class SpeechPatterns(BaseModel):
    sentence_length: SentenceLength
    punctuation_style: PunctuationStyle
    emoji_usage: EmojiUsage
    greeting_style: str
    signoff_style: str
    filler_words: List[str] = Field(default_factory=list)
    contractions: bool = True
    capitalization: CapitalizationStyle


class PreferredWord(BaseModel):
    word: str
    frequency: float = Field(..., ge=0, le=1)
    alternatives: List[str] = Field(default_factory=list)


class DomainTerm(BaseModel):
    term: str
    context: str


class VocabularyPreferences(BaseModel):
    preferred_words: List[PreferredWord] = Field(default_factory=list)
    avoided_words: List[str] = Field(default_factory=list)
    technical_level: TechnicalLevel
    slang_usage: SlangUsage
    domain_specific_terms: List[DomainTerm] = Field(default_factory=list)


class TopicLatency(BaseModel):
    topic: str
    latency_multiplier: float = Field(..., gt=0)


class ResponseTiming(BaseModel):
    avg_response_time: float = Field(..., gt=0)
    thinking_indicators: List[str] = Field(default_factory=list)
    immediate_responses: List[TopicLatency] = Field(default_factory=list)
    delayed_responses: List[TopicLatency] = Field(default_factory=list)


class EmotionalTone(BaseModel):
    baseline_mood: BaselineMood
    emotional_range: EmotionalRange
    empathy_level: float = Field(..., ge=0, le=1)
    humor_integration: float = Field(..., ge=0, le=1)
    formality_scale: float = Field(..., ge=0, le=1)
    enthusiasm_markers: List[str] = Field(default_factory=list)
    concern_markers: List[str] = Field(default_factory=list)


class Anecdote(BaseModel):
    topic: str
    frequency: str  # often | sometimes | rarely
    detail_level: str  # brief | moderate | detailed


class RecurringTopics(BaseModel):
    interests: List[str] = Field(default_factory=list)
    expertise_areas: List[str] = Field(default_factory=list)
    anecdotes: List[Anecdote] = Field(default_factory=list)
    questions_they_ask: List[str] = Field(default_factory=list)


class ReferenceCategory(BaseModel):
    category: str
    examples: List[str] = Field(default_factory=list)


class HumorStyleConfig(BaseModel):
    primary_style: HumorStyle
    secondary_style: Optional[HumorStyle] = None
    joke_frequency: float = Field(..., ge=0, le=1)
    self_deprecating: bool = False
    uses_references: List[ReferenceCategory] = Field(default_factory=list)
    pun_usage: float = Field(..., ge=0, le=1)


class InteractionStyle(BaseModel):
    listening_style: ListeningStyle
    question_asking: QuestionAsking
    validation_patterns: List[str] = Field(default_factory=list)
    conflict_handling: ConflictHandling
    advice_giving: AdviceGiving


class TrainingMetadata(BaseModel):
    data_sources: List[str] = Field(default_factory=list)
    sample_size: int = Field(..., ge=0)
    confidence_score: float = Field(..., ge=0, le=1)
    last_trained: Optional[datetime] = None
    lora_adapter_path: Optional[str] = None
    base_model: str = "Qwen/Qwen2.5-7B-Instruct"


class PersonaConfig(BaseModel):
    """Main persona configuration model."""
    id: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=128)
    version: str
    description: str
    created_at: datetime
    updated_at: datetime
    speech_patterns: SpeechPatterns
    vocabulary_preferences: VocabularyPreferences
    response_timing: ResponseTiming
    emotional_tone: EmotionalTone
    recurring_topics: RecurringTopics
    humor_style: HumorStyleConfig
    interaction_style: InteractionStyle
    training_metadata: TrainingMetadata

    class Config:
        json_schema_extra = {
            "example": {
                "id": "alfie-casual",
                "name": "Alfie (Casual)",
                "version": "1.0.0",
                "description": "Relaxed, friendly conversational style"
            }
        }


# API Request/Response Models

class PersonaCreate(BaseModel):
    id: str
    name: str
    version: str = "1.0.0"
    description: str
    config: Dict[str, Any]


class PersonaUpdate(BaseModel):
    name: Optional[str] = None
    version: Optional[str] = None
    description: Optional[str] = None
    config: Optional[Dict[str, Any]] = None


class PersonaResponse(BaseModel):
    id: str
    name: str
    version: str
    description: str
    created_at: datetime
    updated_at: datetime
    has_lora_adapter: bool
    config_summary: Dict[str, Any]


class TrainRequest(BaseModel):
    persona_id: str
    base_model: str = "Qwen/Qwen2.5-7B-Instruct"
    epochs: int = 3
    batch_size: int = 4
    learning_rate: float = 2e-4
    max_seq_length: int = 512
    use_4bit: bool = True


class TrainResponse(BaseModel):
    job_id: str
    persona_id: str
    status: str  # pending | running | completed | failed
    message: str
    estimated_time_minutes: int


class LoadRequest(BaseModel):
    persona_id: str
    mode: str = "prompt"  # prompt | lora | hybrid


class LoadResponse(BaseModel):
    persona_id: str
    mode: str
    status: str
    load_time_ms: float
    message: str

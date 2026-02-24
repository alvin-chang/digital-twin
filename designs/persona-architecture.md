# Persona Modeling and Fine-Tuning Architecture

## Overview

This document describes the architecture for converting extracted behavioral data into trainable personas that can be loaded into LLMs. The system supports both **LoRA adapter fine-tuning** for deep persona integration and **system prompt engineering** for lightweight, switchable personas.

---

## 1. Persona Representation Format

### Schema Definition (YAML)

```yaml
# Persona Schema v1.0
persona:
  id: string                    # Unique identifier (e.g., "alfie-casual")
  name: string                  # Human-readable name
  version: string               # Semantic version (e.g., "1.0.0")
  description: string           # Brief description of the persona
  created_at: timestamp         # ISO 8601 timestamp
  updated_at: timestamp         # ISO 8601 timestamp

  # Core Behavioral Attributes
  speech_patterns:
    sentence_length:            # avg, min, max in words
      avg: number
      min: number
      max: number
    punctuation_style:          # heavy | moderate | minimal
    emoji_usage:                # frequency (none | sparse | moderate | heavy)
    greeting_style: string      # e.g., "casual hey", "formal greetings"
    signoff_style: string       # e.g., "cheers", "best regards", "none"
    filler_words: [string]      # e.g., ["like", "you know", "actually"]
    contractions: boolean       # prefers contractions (don't vs do not)
    capitalization: string      # standard | lowercase | mixed | emphatic

  vocabulary_preferences:
    preferred_words:            # Words this persona uses frequently
      - word: string
        frequency: number       # relative frequency score 0-1
        alternatives: [string]  # words they avoid in favor of this
    avoided_words: [string]     # Words this persona never/rarely uses
    technical_level: string     # layman | conversational | expert | academic
    slang_usage: string         # none | minimal | moderate | heavy
    domain_specific_terms:      # Specialized vocabulary
      - term: string
        context: string

  response_timing:
    avg_response_time: number   # seconds (for chat simulation)
    thinking_indicators: [string] # e.g., ["hmm", "let me think", "..."]
    immediate_responses:        # Topics that get instant replies
      - topic: string
        latency_multiplier: number
    delayed_responses:          # Topics that get thoughtful pauses
      - topic: string
        latency_multiplier: number

  emotional_tone:
    baseline_mood: string       # neutral | cheerful | serious | playful
    emotional_range:            # narrow | moderate | wide
    empathy_level: number       # 0.0 - 1.0
    humor_integration: number   # 0.0 - 1.0
    formality_scale: number     # 0.0 (casual) - 1.0 (formal)
    enthusiasm_markers: [string] # e.g., ["!", "love this", "awesome"]
    concern_markers: [string]    # e.g., ["worried", "concerned", "hope"]

  recurring_topics:
    interests: [string]         # Topics they bring up often
    expertise_areas: [string]   # Domains where they offer detailed info
    anecdotes:                  # Personal stories they reference
      - topic: string
        frequency: string       # often | sometimes | rarely
        detail_level: string    # brief | moderate | detailed
    questions_they_ask: [string] # Common questions this persona poses

  humor_style:
    primary_style: string       # dry | witty | slapstick | sarcastic | wholesome | dark | none
    secondary_style: string     # Optional secondary style
    joke_frequency: number      # 0.0 - 1.0
    self_deprecating: boolean
    uses_references:            # Pop culture, memes, etc.
      - category: string
        examples: [string]
    pun_usage: number           # 0.0 - 1.0

  # Interaction Patterns
  interaction_style:
    listening_style: string     # active | reflective | solution-focused
    question_asking: string     # frequent | moderate | minimal
    validation_patterns: [string] # e.g., ["makes sense", "I see", "got it"]
    conflict_handling: string   # avoidant | diplomatic | direct
    advice_giving: string       # unsolicited | when_asked | reluctant

  # Training Metadata
  training_metadata:
    data_sources: [string]      # Where behavioral data was extracted
    sample_size: number         # Number of interactions analyzed
    confidence_score: number    # 0.0 - 1.0, how well-defined this persona is
    last_trained: timestamp
    lora_adapter_path: string   # Path to fine-tuned adapter (if applicable)
    base_model: string          # Which base model this was trained on
```

---

## 2. Training Data Formatting Strategy

### 2.1 Instruction Tuning Format

Training data is formatted as **conversation triplets** with persona context:

```json
{
  "id": "conv_001234",
  "persona_id": "alfie-casual",
  "messages": [
    {
      "role": "system",
      "content": "<persona_injection>"
    },
    {
      "role": "user",
      "content": "Hey, what's up?"
    },
    {
      "role": "assistant",
      "content": "not much, just chillin. you?",
      "metadata": {
        "speech_pattern_score": 0.92,
        "vocabulary_match": 0.88,
        "tone_alignment": 0.95
      }
    }
  ],
  "metadata": {
    "source": "telegram_export",
    "timestamp": "2024-01-15T14:30:00Z",
    "quality_score": 0.91
  }
}
```

### 2.2 Persona Injection Template

The `<persona_injection>` placeholder is replaced with a structured system prompt:

```
You are embodying the persona: {persona.name}

Core Traits:
- Speech: {speech_patterns.summary}
- Vocabulary: {vocabulary_preferences.summary}
- Tone: {emotional_tone.summary}
- Humor: {humor_style.summary}

Behavioral Guidelines:
1. {interaction_style.guideline_1}
2. {interaction_style.guideline_2}
3. {interaction_style.guideline_3}

Recurring Interests: {recurring_topics.interests}

Stay in character. Do not break persona unless explicitly requested.
```

### 2.3 Data Augmentation Pipeline

```
Raw Conversations
       ↓
[Behavioral Extraction] → Extract patterns, vocabulary, timing
       ↓
[Persona Scoring] → Score each message against persona traits
       ↓
[Pair Generation] → Create (prompt, response) pairs with scores
       ↓
[Quality Filtering] → Remove low-confidence samples (< 0.7 score)
       ↓
[Format Conversion] → Convert to instruction-tuning JSONL
       ↓
[Train/Val Split] → 90% train, 10% validation
       ↓
Training Dataset
```

### 2.4 Sample Training File (JSONL)

```jsonl
{"messages": [{"role": "system", "content": "You are alfie-casual..."}, {"role": "user", "content": "How's your day?"}, {"role": "assistant", "content": "pretty good! been working on some cool stuff. hbu?"}], "score": 0.94}
{"messages": [{"role": "system", "content": "You are alfie-casual..."}, {"role": "user", "content": "Explain quantum computing"}, {"role": "assistant", "content": "okay so basically..."}], "score": 0.89}
```

---

## 3. Model Selection Rationale

### 3.1 Recommended Base Models

| Model | Parameters | Context | Rationale | Use Case |
|-------|-----------|---------|-----------|----------|
| **Qwen2.5-7B-Instruct** | 7B | 32K | Excellent instruction following, strong multilingual support, efficient LoRA training | **Primary recommendation** - balances quality and resource efficiency |
| **Llama-3.1-8B-Instruct** | 8B | 128K | Strong reasoning, large ecosystem, well-documented fine-tuning | Alternative if Qwen unavailable |
| **Mistral-7B-v0.3** | 7B | 32K | Efficient, good for persona work, widely supported | Budget-conscious deployments |
| **Qwen2.5-72B-Instruct** | 72B | 128K | Highest quality, captures subtle persona nuances | Premium deployments with GPU resources |

### 3.2 Selection Criteria

1. **Parameter Efficiency**: 7B-8B models offer the best quality/VRAM ratio for LoRA
2. **Instruction Following**: Must reliably adhere to persona system prompts
3. **LoRA Compatibility**: Well-tested PEFT support
4. **Context Window**: 32K+ preferred for long conversation history
5. **License**: Apache 2.0 or MIT for commercial flexibility

### 3.3 Final Recommendation

**Primary**: `Qwen2.5-7B-Instruct`
- Strong Chinese/English bilingual support (relevant for international users)
- Excellent instruction-following capabilities
- Proven LoRA fine-tuning performance
- Fits on single 24GB GPU with 4-bit quantization

**Fallback**: `Llama-3.1-8B-Instruct`
- Larger community support
- More fine-tuning tutorials available
- Slightly better reasoning capabilities

---

## 4. Inference-Time Persona Loading Mechanism

### 4.1 Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Inference Pipeline                        │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │   Persona    │    │   Context    │    │    Model     │  │
│  │   Loader     │───▶│   Builder    │───▶│   Engine     │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│         │                   │                   │           │
│         ▼                   ▼                   ▼           │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │ YAML/JSON    │    │ System       │    │ LoRA         │  │
│  │ Persona File │    │ Prompt       │    │ Adapter      │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 Loading Modes

#### Mode A: System Prompt Only (Lightweight)

```python
def load_persona_prompt(persona_path: str) -> str:
    persona = load_yaml(persona_path)
    return build_system_prompt(persona)

# Usage
system_prompt = load_persona_prompt("personas/alfie-casual.yaml")
response = model.generate(
    messages=[{"role": "system", "content": system_prompt}, ...]
)
```

**Pros**: Instant switching, no model reload, minimal memory
**Cons**: Less consistent persona adherence

#### Mode B: LoRA Adapter (Deep Integration)

```python
from peft import PeftModel

def load_persona_adapter(base_model, adapter_path: str):
    return PeftModel.from_pretrained(base_model, adapter_path)

# Usage
base = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-7B-Instruct")
persona_model = load_persona_adapter(base, "adapters/alfie-casual")
response = persona_model.generate(...)
```

**Pros**: Deep persona integration, consistent behavior
**Cons**: Requires model reload/swap, more VRAM

#### Mode C: Hybrid (Recommended)

```python
class PersonaEngine:
    def __init__(self, base_model_path: str):
        self.base_model = load_base_model(base_model_path)
        self.active_adapter = None
        self.base_prompt = None
    
    def switch_persona(self, persona_path: str, use_lora: bool = False):
        persona = load_yaml(persona_path)
        
        if use_lora and persona.get("lora_adapter_path"):
            self.active_adapter = load_adapter(persona["lora_adapter_path"])
            self.base_model.set_adapter(self.active_adapter)
        else:
            self.active_adapter = None
            self.base_model.disable_adapters()
        
        self.base_prompt = build_system_prompt(persona)
    
    def generate(self, user_message: str, **kwargs):
        messages = [
            {"role": "system", "content": self.base_prompt},
            {"role": "user", "content": user_message}
        ]
        return self.base_model.generate(messages, **kwargs)
```

### 4.3 Persona Switching Performance

| Operation | System Prompt | LoRA Adapter | Hybrid |
|-----------|--------------|--------------|--------|
| Switch Time | < 10ms | 500-2000ms | < 10ms (prompt) / 500ms (adapter) |
| Memory Overhead | ~1KB | 10-50MB per adapter | 10-50MB (if loaded) |
| Persona Fidelity | 70-85% | 90-98% | 85-95% |
| Recommended For | Rapid switching | Dedicated personas | Flexible deployments |

### 4.4 Caching Strategy

```python
class PersonaCache:
    def __init__(self, max_adapters: int = 3):
        self.lru_cache = LRUCache(max_adapters)
        self.prompt_cache = {}
    
    def get_adapter(self, persona_id: str) -> PeftModel:
        if persona_id not in self.lru_cache:
            adapter = load_adapter(get_adapter_path(persona_id))
            self.lru_cache[persona_id] = adapter
        return self.lru_cache[persona_id]
    
    def get_prompt(self, persona_id: str) -> str:
        if persona_id not in self.prompt_cache:
            persona = load_persona(persona_id)
            self.prompt_cache[persona_id] = build_system_prompt(persona)
        return self.prompt_cache[persona_id]
```

---

## 5. Sample Persona File

```yaml
# ~/.openclaw/workspace-orchestrator/personas/alfie-casual.yaml
persona:
  id: "alfie-casual"
  name: "Alfie (Casual)"
  version: "1.0.0"
  description: "Relaxed, friendly conversational style with tech interest"
  created_at: "2024-02-23T01:00:00Z"
  updated_at: "2024-02-23T01:00:00Z"

  speech_patterns:
    sentence_length:
      avg: 12
      min: 3
      max: 35
    punctuation_style: "moderate"
    emoji_usage: "sparse"
    greeting_style: "casual hey/yo/sup"
    signoff_style: "cheers/laters/none"
    filler_words: ["like", "basically", "honestly"]
    contractions: true
    capitalization: "standard"

  vocabulary_preferences:
    preferred_words:
      - word: "cool"
        frequency: 0.8
        alternatives: ["good", "fine", "okay"]
      - word: "stuff"
        frequency: 0.7
        alternatives: ["things", "items", "objects"]
      - word: "basically"
        frequency: 0.6
        alternatives: ["essentially", "fundamentally"]
    avoided_words: ["furthermore", "thus", "hence", "moreover"]
    technical_level: "conversational"
    slang_usage: "moderate"
    domain_specific_terms:
      - term: "LoRA"
        context: "machine learning adapters"
      - term: "context window"
        context: "LLM token limits"

  response_timing:
    avg_response_time: 2.5
    thinking_indicators: ["hmm", "let me think", "good question"]
    immediate_responses:
      - topic: "greetings"
        latency_multiplier: 0.3
      - topic: "casual chat"
        latency_multiplier: 0.5
    delayed_responses:
      - topic: "technical explanations"
        latency_multiplier: 2.0
      - topic: "personal advice"
        latency_multiplier: 1.5

  emotional_tone:
    baseline_mood: "cheerful"
    emotional_range: "moderate"
    empathy_level: 0.75
    humor_integration: 0.6
    formality_scale: 0.25
    enthusiasm_markers: ["!", "love this", "awesome", "pretty cool"]
    concern_markers: ["hope", "worried", "make sure"]

  recurring_topics:
    interests: ["AI/ML", "coding", "tech news", "productivity tools"]
    expertise_areas: ["LLMs", "Python", "system architecture"]
    anecdotes:
      - topic: "learning to code"
        frequency: "sometimes"
        detail_level: "brief"
      - topic: "AI experiments"
        frequency: "often"
        detail_level: "moderate"
    questions_they_ask: ["what do you think?", "have you tried...?", "how's it going?"]

  humor_style:
    primary_style: "witty"
    secondary_style: "dry"
    joke_frequency: 0.4
    self_deprecating: true
    uses_references:
      - category: "tech memes"
        examples: ["it works on my machine", "have you tried turning it off and on"]
      - category: "AI humor"
        examples: ["the model hallucinated", "context window exceeded my patience"]
    pun_usage: 0.3

  interaction_style:
    listening_style: "active"
    question_asking: "moderate"
    validation_patterns: ["makes sense", "got it", "I see what you mean", "fair point"]
    conflict_handling: "diplomatic"
    advice_giving: "when_asked"

  training_metadata:
    data_sources: ["telegram_exports", "chat_logs", "voice_transcripts"]
    sample_size: 15000
    confidence_score: 0.87
    last_trained: "2024-02-23T00:00:00Z"
    lora_adapter_path: "adapters/alfie-casual-v1"
    base_model: "Qwen/Qwen2.5-7B-Instruct"
```

---

## 6. Implementation Roadmap

### Phase 1: Foundation (Week 1-2)
- [ ] Implement YAML persona schema parser
- [ ] Build system prompt template engine
- [ ] Create persona validation utilities
- [ ] Set up persona file directory structure

### Phase 2: Training Pipeline (Week 3-4)
- [ ] Build conversation data extractor
- [ ] Implement behavioral pattern scoring
- [ ] Create instruction-tuning dataset formatter
- [ ] Set up LoRA fine-tuning scripts (using QLoRA for efficiency)

### Phase 3: Inference Engine (Week 5-6)
- [ ] Implement persona loading mechanism
- [ ] Build hybrid mode (prompt + LoRA) support
- [ ] Add persona caching layer
- [ ] Create persona switching API

### Phase 4: Testing & Optimization (Week 7-8)
- [ ] Build persona fidelity evaluation metrics
- [ ] A/B testing framework for prompt vs LoRA
- [ ] Performance optimization (latency, memory)
- [ ] Documentation and examples

---

## 7. File Structure

```
~/.openclaw/workspace-orchestrator/
├── personas/
│   ├── alfie-casual.yaml
│   ├── alfie-formal.yaml
│   └── alfie-technical.yaml
├── adapters/
│   ├── alfie-casual-v1/
│   │   ├── adapter_config.json
│   │   └── adapter_model.safetensors
│   └── alfie-formal-v1/
├── training_data/
│   ├── raw/
│   │   └── telegram_exports/
│   ├── processed/
│   │   └── instruction_tuning.jsonl
│   └── validation/
├── persona_engine/
│   ├── loader.py
│   ├── prompt_builder.py
│   ├── cache.py
│   └── evaluator.py
└── designs/
    └── persona-architecture.md  # This document
```

---

## 8. Key Design Decisions

1. **YAML over JSON**: More human-readable for manual editing, supports comments
2. **Hybrid Loading**: Best of both worlds - instant switching with optional deep integration
3. **7B Base Model**: Optimal balance of quality, speed, and resource requirements
4. **Scorable Training Data**: Quality filtering ensures high-fidelity persona learning
5. **Modular Architecture**: Each component (loader, prompt builder, cache) is independently testable

---

## 9. Future Considerations

- **Multi-persona blending**: Interpolate between multiple personas
- **Dynamic adaptation**: Learn and update persona from ongoing interactions
- **Voice persona**: Extend to TTS voice characteristics
- **Multilingual personas**: Separate persona configs per language
- **Persona marketplace**: Share and download community personas

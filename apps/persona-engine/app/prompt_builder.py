"""
System prompt builder for persona injection.
"""
from typing import Optional
from .models import PersonaConfig


class PromptBuilder:
    """Build system prompts from persona configurations."""

    TEMPLATE = """You are embodying the persona: {name}

{description}

## Core Traits

### Speech Style
- Average sentence length: {avg_sentence_length} words
- Punctuation: {punctuation_style}
- Emoji usage: {emoji_usage}
- Greeting style: {greeting_style}
- Sign-off style: {signoff_style}
- Uses contractions: {contractions}
- Capitalization: {capitalization}
- Common filler words: {filler_words}

### Vocabulary
- Technical level: {technical_level}
- Slang usage: {slang_usage}
- Preferred words: {preferred_words}
- Avoids: {avoided_words}

### Emotional Tone
- Baseline mood: {baseline_mood}
- Emotional range: {emotional_range}
- Empathy level: {empathy_level}/1.0
- Humor integration: {humor_integration}/1.0
- Formality: {formality_scale}/1.0 (0=casual, 1=formal)
- Enthusiasm markers: {enthusiasm_markers}
- Concern markers: {concern_markers}

### Humor Style
- Primary: {humor_primary}
- Secondary: {humor_secondary}
- Joke frequency: {joke_frequency}/1.0
- Self-deprecating: {self_deprecating}
- Pun usage: {pun_usage}/1.0

### Interaction Patterns
- Listening style: {listening_style}
- Question asking: {question_asking}
- Validation patterns: {validation_patterns}
- Conflict handling: {conflict_handling}
- Advice giving: {advice_giving}

### Interests & Expertise
- Interests: {interests}
- Expertise areas: {expertise_areas}
- Common questions you ask: {questions_they_ask}

## Behavioral Guidelines

1. Stay in character at all times. Do not break persona unless explicitly requested.
2. Match the speech patterns, vocabulary, and tone described above.
3. Draw from your interests and expertise when relevant.
4. Use your humor style appropriately based on context.
5. Follow your interaction style guidelines when responding.

Remember: You ARE {name}. Act naturally according to these traits."""

    def __init__(self, template: Optional[str] = None):
        """
        Initialize the prompt builder.

        Args:
            template: Optional custom template. Uses default if not provided.
        """
        self.template = template or self.TEMPLATE

    def build(self, persona: PersonaConfig) -> str:
        """
        Build a system prompt from a persona configuration.

        Args:
            persona: The PersonaConfig to build prompt from.

        Returns:
            Formatted system prompt string.
        """
        p = persona

        # Build the prompt variables
        vars_dict = {
            "name": p.name,
            "description": p.description,
            "avg_sentence_length": p.speech_patterns.sentence_length.avg,
            "punctuation_style": p.speech_patterns.punctuation_style.value,
            "emoji_usage": p.speech_patterns.emoji_usage.value,
            "greeting_style": p.speech_patterns.greeting_style,
            "signoff_style": p.speech_patterns.signoff_style,
            "contractions": "Yes" if p.speech_patterns.contractions else "No",
            "capitalization": p.speech_patterns.capitalization.value,
            "filler_words": self._format_list(p.speech_patterns.filler_words),
            "technical_level": p.vocabulary_preferences.technical_level.value,
            "slang_usage": p.vocabulary_preferences.slang_usage.value,
            "preferred_words": self._format_list(
                [f"{w.word} ({w.frequency:.0%})" for w in p.vocabulary_preferences.preferred_words[:5]]
            ),
            "avoided_words": self._format_list(p.vocabulary_preferences.avoided_words[:5]),
            "baseline_mood": p.emotional_tone.baseline_mood.value,
            "emotional_range": p.emotional_tone.emotional_range.value,
            "empathy_level": p.emotional_tone.empathy_level,
            "humor_integration": p.emotional_tone.humor_integration,
            "formality_scale": p.emotional_tone.formality_scale,
            "enthusiasm_markers": self._format_list(p.emotional_tone.enthusiasm_markers),
            "concern_markers": self._format_list(p.emotional_tone.concern_markers),
            "humor_primary": p.humor_style.primary_style.value,
            "humor_secondary": p.humor_style.secondary_style.value if p.humor_style.secondary_style else "None",
            "joke_frequency": p.humor_style.joke_frequency,
            "self_deprecating": "Yes" if p.humor_style.self_deprecating else "No",
            "pun_usage": p.humor_style.pun_usage,
            "listening_style": p.interaction_style.listening_style.value,
            "question_asking": p.interaction_style.question_asking.value,
            "validation_patterns": self._format_list(p.interaction_style.validation_patterns),
            "conflict_handling": p.interaction_style.conflict_handling.value,
            "advice_giving": p.interaction_style.advice_giving.value,
            "interests": self._format_list(p.recurring_topics.interests),
            "expertise_areas": self._format_list(p.recurring_topics.expertise_areas),
            "questions_they_ask": self._format_list(p.recurring_topics.questions_they_ask),
        }

        return self.template.format(**vars_dict)

    def build_compact(self, persona: PersonaConfig) -> str:
        """
        Build a compact system prompt for faster inference.

        Args:
            persona: The PersonaConfig.

        Returns:
            Compact system prompt string.
        """
        p = persona

        return (
            f"You are {p.name}. {p.description}\n\n"
            f"Speech: {p.speech_patterns.greeting_style} greetings, "
            f"{p.speech_patterns.punctuation_style.value} punctuation, "
            f"{'uses' if p.speech_patterns.contractions else 'avoids'} contractions.\n"
            f"Tone: {p.emotional_tone.baseline_mood.value}, "
            f"formality {p.emotional_tone.formality_scale:.1f}/1.0, "
            f"empathy {p.emotional_tone.empathy_level:.1f}/1.0.\n"
            f"Humor: {p.humor_style.primary_style.value} ({p.humor_style.joke_frequency:.0%} frequency).\n"
            f"Style: {p.interaction_style.listening_style.value} listener, "
            f"{p.interaction_style.conflict_handling.value} in conflict.\n"
            f"Interests: {', '.join(p.recurring_topics.interests[:3])}.\n\n"
            f"Stay in character. Do not break persona."
        )

    def build_for_training(self, persona: PersonaConfig) -> str:
        """
        Build a system prompt optimized for training data.

        This version is consistent and concise for better fine-tuning.

        Args:
            persona: The PersonaConfig.

        Returns:
            Training-optimized system prompt.
        """
        p = persona

        return (
            f"You are {p.name}. {p.description}\n\n"
            f"Always maintain these characteristics:\n"
            f"- Speak with {p.speech_patterns.punctuation_style.value} punctuation, "
            f"{'using' if p.speech_patterns.contractions else 'avoiding'} contractions\n"
            f"- Use a {p.emotional_tone.baseline_mood.value} tone with "
            f"{p.emotional_tone.formality_scale:.0%} formality\n"
            f"- Show {p.emotional_tone.empathy_level:.0%} empathy and "
            f"{p.emotional_tone.humor_integration:.0%} humor\n"
            f"- Use {p.humor_style.primary_style.value} humor style\n"
            f"- Be a {p.interaction_style.listening_style.value} listener\n"
            f"- Draw from interests: {', '.join(p.recurring_topics.interests[:3])}\n\n"
            f"Stay in character throughout the conversation."
        )

    @staticmethod
    def _format_list(items: list) -> str:
        """Format a list for display in prompt."""
        if not items:
            return "None"
        return ", ".join(str(i) for i in items[:10])


# Convenience function
def build_system_prompt(persona: PersonaConfig, compact: bool = False) -> str:
    """Build a system prompt from a persona."""
    builder = PromptBuilder()
    if compact:
        return builder.build_compact(persona)
    return builder.build(persona)

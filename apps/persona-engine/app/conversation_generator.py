"""
Conversation generator from behavioral signatures.
Generates synthetic training conversations based on persona traits.
"""
import random
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from .models import PersonaConfig
from .prompt_builder import PromptBuilder


class ConversationGenerator:
    """Generate synthetic training conversations from persona configurations."""

    # Topic templates for different categories
    GREETINGS = [
        "Hey, how's it going?",
        "What's up?",
        "Hi there! How are you?",
        "Yo, what's new?",
        "Hey! Long time no talk.",
        "Sup?",
        "Hello! How's your day going?",
    ]

    CASUAL_TOPICS = [
        "What have you been up to lately?",
        "Any plans for the weekend?",
        "Did you see that thing about {topic}?",
        "I've been thinking about {topic} recently.",
        "Have you tried any new {topic} stuff?",
    ]

    TECHNICAL_TOPICS = [
        "Can you explain {topic} to me?",
        "I'm working on a {topic} project. Any tips?",
        "What's the best way to learn {topic}?",
        "How does {topic} actually work?",
        "I'm stuck on this {topic} problem...",
    ]

    ADVICE_TOPICS = [
        "I'm feeling a bit overwhelmed lately. Any advice?",
        "How do you stay motivated?",
        "What's your take on {topic}?",
        "I need help figuring out {topic}.",
    ]

    def __init__(self, persona: PersonaConfig, seed: Optional[int] = None):
        """
        Initialize the conversation generator.

        Args:
            persona: The persona to generate conversations for.
            seed: Optional random seed for reproducibility.
        """
        self.persona = persona
        self.prompt_builder = PromptBuilder()
        self.rng = random.Random(seed)

    def generate_conversation(
        self,
        topic_type: str = "mixed",
        num_turns: int = 4,
        include_metadata: bool = True
    ) -> Dict[str, Any]:
        """
        Generate a single training conversation.

        Args:
            topic_type: Type of conversation (greeting, casual, technical, advice, mixed).
            num_turns: Number of conversation turns (user-assistant pairs).
            include_metadata: Whether to include scoring metadata.

        Returns:
            Conversation dict in instruction-tuning format.
        """
        # Determine topics to use
        if topic_type == "mixed":
            topic_type = self.rng.choice(["greeting", "casual", "technical", "advice"])

        # Generate system prompt
        system_prompt = self.prompt_builder.build_for_training(self.persona)

        # Generate messages
        messages = [{"role": "system", "content": system_prompt}]

        # Generate conversation turns
        for i in range(num_turns):
            # User message
            user_msg = self._generate_user_message(topic_type if i == 0 else "followup")
            messages.append({"role": "user", "content": user_msg})

            # Assistant response (simulated based on persona)
            assistant_msg = self._generate_assistant_response(user_msg, topic_type)
            
            if include_metadata:
                messages.append({
                    "role": "assistant",
                    "content": assistant_msg,
                    "metadata": {
                        "speech_pattern_score": self._score_speech_pattern(assistant_msg),
                        "vocabulary_match": self._score_vocabulary(assistant_msg),
                        "tone_alignment": self._score_tone(assistant_msg),
                    }
                })
            else:
                messages.append({"role": "assistant", "content": assistant_msg})

        conversation = {
            "id": f"conv_{uuid.uuid4().hex[:8]}",
            "persona_id": self.persona.id,
            "messages": messages,
            "metadata": {
                "source": "synthetic_generation",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "topic_type": topic_type,
                "quality_score": self._calculate_overall_quality(messages),
            }
        }

        return conversation

    def generate_batch(
        self,
        count: int,
        topic_distribution: Optional[Dict[str, float]] = None,
        min_turns: int = 2,
        max_turns: int = 6
    ) -> List[Dict[str, Any]]:
        """
        Generate a batch of training conversations.

        Args:
            count: Number of conversations to generate.
            topic_distribution: Dict mapping topic types to probabilities.
            min_turns: Minimum conversation turns.
            max_turns: Maximum conversation turns.

        Returns:
            List of conversation dicts.
        """
        if topic_distribution is None:
            topic_distribution = {
                "greeting": 0.2,
                "casual": 0.4,
                "technical": 0.25,
                "advice": 0.15,
            }

        conversations = []
        topics = list(topic_distribution.keys())
        weights = list(topic_distribution.values())

        for _ in range(count):
            topic_type = self.rng.choices(topics, weights=weights)[0]
            num_turns = self.rng.randint(min_turns, max_turns)
            conv = self.generate_conversation(topic_type, num_turns)
            conversations.append(conv)

        return conversations

    def _generate_user_message(self, topic_type: str) -> str:
        """Generate a simulated user message."""
        interests = self.persona.recurring_topics.interests or ["tech", "coding", "AI"]
        topic = self.rng.choice(interests)

        if topic_type == "greeting":
            return self.rng.choice(self.GREETINGS)
        elif topic_type == "casual":
            template = self.rng.choice(self.CASUAL_TOPICS)
            return template.format(topic=topic)
        elif topic_type == "technical":
            template = self.rng.choice(self.TECHNICAL_TOPICS)
            return template.format(topic=topic)
        elif topic_type == "advice":
            template = self.rng.choice(self.ADVICE_TOPICS)
            return template.format(topic=topic)
        else:  # followup
            followups = [
                "That's interesting! Tell me more.",
                "Yeah, I've been wondering about that too.",
                "Makes sense. What do you think about...?",
                "Cool! Have you tried...?",
                "I see. How does that work exactly?",
            ]
            return self.rng.choice(followups)

    def _generate_assistant_response(self, user_msg: str, topic_type: str) -> str:
        """Generate a persona-consistent assistant response."""
        p = self.persona

        # Get persona traits
        greeting_style = p.speech_patterns.greeting_style.lower()
        uses_contractions = p.speech_patterns.contractions
        filler_words = p.speech_patterns.filler_words or []
        enthusiasm = p.emotional_tone.enthusiasm_markers or []
        validation = p.interaction_style.validation_patterns or []

        # Build response based on topic type
        if topic_type == "greeting":
            responses = [
                f"{'hey' if 'hey' in greeting_style else 'hi'}! {'pretty good' if p.emotional_tone.baseline_mood.value == 'cheerful' else 'doing alright'}, thanks!",
                f"not much, just chillin. you?",
                f"{'yo' if 'yo' in greeting_style else 'hey'}! all good here, how about you?",
            ]
        elif topic_type == "casual":
            filler = self.rng.choice(filler_words) if filler_words else ""
            enthusiasm_marker = self.rng.choice(enthusiasm) if enthusiasm else ""
            responses = [
                f"{'oh ' + filler if filler else 'oh'}yeah, I've been into that lately! {enthusiasm_marker}",
                f"{'honestly ' if filler else ''}same here! it's {'pretty cool' if 'cool' in str(p.vocabulary_preferences.preferred_words) else 'interesting'}",
                f"{'like ' if filler else ''}totally! I was just thinking about that",
            ]
        elif topic_type == "technical":
            thinking = self.rng.choice(p.response_timing.thinking_indicators) if p.response_timing.thinking_indicators else "hmm"
            responses = [
                f"{thinking}, good question! so basically it's about...",
                f"{'okay ' if uses_contractions else 'ok'}so the way I think about it is...",
                f"{'let me think' if thinking not in user_msg else 'right'}... essentially what's happening is...",
            ]
        else:  # advice
            empathy_marker = self.rng.choice(p.emotional_tone.concern_markers) if p.emotional_tone.concern_markers else ""
            validation_pat = self.rng.choice(validation) if validation else ""
            responses = [
                f"{validation_pat}. I {'hope' if 'hope' in empathy_marker else 'think'} things work out for you!",
                f"{'that makes sense' if validation else 'i see'}. have you tried...?",
                f"{'fair point' if validation else 'got it'}. maybe consider...?",
            ]

        response = self.rng.choice(responses)

        # Apply persona modifications
        if not uses_contractions:
            response = response.replace("don't", "do not").replace("it's", "it is")
            response = response.replace("i'm", "I am").replace("i've", "I have")

        # Add signoff occasionally
        if self.rng.random() < 0.3 and p.speech_patterns.signoff_style != "none":
            signoffs = p.speech_patterns.signoff_style.split('/')
            response += f" {self.rng.choice(signoffs)}"

        return response

    def _score_speech_pattern(self, text: str) -> float:
        """Score how well text matches persona speech patterns."""
        score = 0.5  # Base score

        p = self.persona
        sl = p.speech_patterns.sentence_length

        # Check sentence length
        words = len(text.split())
        if sl.min <= words <= sl.max:
            score += 0.2
            if abs(words - sl.avg) < 3:
                score += 0.1

        # Check contractions
        has_contractions = any(c in text for c in ["don't", "it's", "i'm", "you're", "we're"])
        if p.speech_patterns.contractions == has_contractions:
            score += 0.1

        # Check capitalization
        if p.speech_patterns.capitalization.value == "lowercase" and text.islower():
            score += 0.1
        elif p.speech_patterns.capitalization.value == "standard" and text[0].isupper():
            score += 0.05

        return min(1.0, score)

    def _score_vocabulary(self, text: str) -> float:
        """Score vocabulary alignment."""
        score = 0.5
        text_lower = text.lower()

        p = self.persona

        # Check preferred words
        for pw in p.vocabulary_preferences.preferred_words:
            if pw.word.lower() in text_lower:
                score += pw.frequency * 0.1

        # Check avoided words
        for aw in p.vocabulary_preferences.avoided_words:
            if aw.lower() in text_lower:
                score -= 0.15

        return max(0.0, min(1.0, score))

    def _score_tone(self, text: str) -> float:
        """Score emotional tone alignment."""
        score = 0.5

        p = self.persona

        # Check enthusiasm markers
        for marker in p.emotional_tone.enthusiasm_markers:
            if marker in text:
                score += 0.1

        # Check concern markers
        for marker in p.emotional_tone.concern_markers:
            if marker in text:
                score += 0.05

        # Check formality (simple heuristic)
        formal_words = ["furthermore", "thus", "hence", "moreover", "therefore"]
        informal_words = ["cool", "stuff", "basically", "like", "yeah"]

        formal_count = sum(1 for w in formal_words if w in text.lower())
        informal_count = sum(1 for w in informal_words if w in text.lower())

        formality_score = (informal_count - formal_count) / 10
        target_formality = 1.0 - p.emotional_tone.formality_scale  # Invert since 0=casual

        if abs(formality_score - target_formality) < 0.3:
            score += 0.15

        return min(1.0, score)

    def _calculate_overall_quality(self, messages: List[Dict]) -> float:
        """Calculate overall conversation quality score."""
        if len(messages) < 3:
            return 0.0

        # Get assistant messages
        assistant_msgs = [m for m in messages if m.get("role") == "assistant"]
        if not assistant_msgs:
            return 0.0

        # Average the scores
        scores = []
        for msg in assistant_msgs:
            if "metadata" in msg:
                meta = msg["metadata"]
                avg = (
                    meta.get("speech_pattern_score", 0.5) +
                    meta.get("vocabulary_match", 0.5) +
                    meta.get("tone_alignment", 0.5)
                ) / 3
                scores.append(avg)

        return sum(scores) / len(scores) if scores else 0.5

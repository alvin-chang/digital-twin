"""
Tests for persona loading and switching.
"""
import pytest
import time
from pathlib import Path
from datetime import datetime

from app.loader import PersonaLoader, load_persona
from app.prompt_builder import PromptBuilder, build_system_prompt
from app.cache import PersonaCache, LRUCache
from app.models import PersonaConfig


class TestPersonaLoader:
    """Tests for the PersonaLoader class."""

    @pytest.fixture
    def loader(self, tmp_path):
        """Create a loader with a temporary personas directory."""
        return PersonaLoader(str(tmp_path))

    @pytest.fixture
    def sample_persona(self):
        """Create a sample persona config."""
        return PersonaConfig(
            id="test-persona",
            name="Test Persona",
            version="1.0.0",
            description="A test persona",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            speech_patterns={
                "sentence_length": {"avg": 10, "min": 3, "max": 20},
                "punctuation_style": "moderate",
                "emoji_usage": "sparse",
                "greeting_style": "casual",
                "signoff_style": "none",
                "filler_words": ["like"],
                "contractions": True,
                "capitalization": "standard",
            },
            vocabulary_preferences={
                "preferred_words": [],
                "avoided_words": [],
                "technical_level": "conversational",
                "slang_usage": "moderate",
                "domain_specific_terms": [],
            },
            response_timing={
                "avg_response_time": 2.0,
                "thinking_indicators": [],
                "immediate_responses": [],
                "delayed_responses": [],
            },
            emotional_tone={
                "baseline_mood": "neutral",
                "emotional_range": "moderate",
                "empathy_level": 0.5,
                "humor_integration": 0.5,
                "formality_scale": 0.5,
                "enthusiasm_markers": [],
                "concern_markers": [],
            },
            recurring_topics={
                "interests": ["testing"],
                "expertise_areas": [],
                "anecdotes": [],
                "questions_they_ask": [],
            },
            humor_style={
                "primary_style": "none",
                "joke_frequency": 0.0,
                "self_deprecating": False,
                "uses_references": [],
                "pun_usage": 0.0,
            },
            interaction_style={
                "listening_style": "active",
                "question_asking": "moderate",
                "validation_patterns": [],
                "conflict_handling": "diplomatic",
                "advice_giving": "when_asked",
            },
            training_metadata={
                "data_sources": [],
                "sample_size": 0,
                "confidence_score": 0.0,
                "base_model": "Qwen/Qwen2.5-7B-Instruct",
            },
        )

    def test_save_and_load(self, loader, sample_persona):
        """Test saving and loading a persona."""
        # Save
        path = loader.save(sample_persona)
        assert Path(path).exists()

        # Load
        loaded = loader.load("test-persona")
        assert loaded.id == sample_persona.id
        assert loaded.name == sample_persona.name
        assert loaded.version == sample_persona.version

    def test_list_personas(self, loader, sample_persona):
        """Test listing personas."""
        loader.save(sample_persona)
        personas = loader.list_personas()
        assert "test-persona" in personas

    def test_exists(self, loader, sample_persona):
        """Test checking if persona exists."""
        assert not loader.exists("test-persona")
        loader.save(sample_persona)
        assert loader.exists("test-persona")

    def test_delete(self, loader, sample_persona):
        """Test deleting a persona."""
        loader.save(sample_persona)
        assert loader.exists("test-persona")
        
        result = loader.delete("test-persona")
        assert result is True
        assert not loader.exists("test-persona")

    def test_load_nonexistent(self, loader):
        """Test loading a nonexistent persona."""
        with pytest.raises(FileNotFoundError):
            loader.load("nonexistent")

    def test_cache(self, loader, sample_persona):
        """Test that loading is cached."""
        loader.save(sample_persona)
        
        # First load (from disk)
        start = time.perf_counter()
        loader.load("test-persona")
        first_time = time.perf_counter() - start

        # Second load (from cache)
        start = time.perf_counter()
        loader.load("test-persona")
        second_time = time.perf_counter() - start

        # Cache should be faster
        assert second_time < first_time

    def test_clear_cache(self, loader, sample_persona):
        """Test clearing the cache."""
        loader.save(sample_persona)
        loader.load("test-persona")
        
        loader.clear_cache()
        
        # Should still exist on disk
        assert loader.exists("test-persona")


class TestPromptBuilder:
    """Tests for the PromptBuilder class."""

    @pytest.fixture
    def sample_persona(self):
        """Create a sample persona config."""
        return PersonaConfig(
            id="test-persona",
            name="Test Persona",
            version="1.0.0",
            description="A test persona for prompt building",
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            speech_patterns={
                "sentence_length": {"avg": 10, "min": 3, "max": 20},
                "punctuation_style": "moderate",
                "emoji_usage": "sparse",
                "greeting_style": "casual hey",
                "signoff_style": "cheers",
                "filler_words": ["like", "basically"],
                "contractions": True,
                "capitalization": "standard",
            },
            vocabulary_preferences={
                "preferred_words": [],
                "avoided_words": [],
                "technical_level": "conversational",
                "slang_usage": "moderate",
                "domain_specific_terms": [],
            },
            response_timing={
                "avg_response_time": 2.0,
                "thinking_indicators": [],
                "immediate_responses": [],
                "delayed_responses": [],
            },
            emotional_tone={
                "baseline_mood": "cheerful",
                "emotional_range": "moderate",
                "empathy_level": 0.75,
                "humor_integration": 0.6,
                "formality_scale": 0.25,
                "enthusiasm_markers": ["awesome"],
                "concern_markers": ["hope"],
            },
            recurring_topics={
                "interests": ["AI", "coding"],
                "expertise_areas": ["Python"],
                "anecdotes": [],
                "questions_they_ask": ["what do you think?"],
            },
            humor_style={
                "primary_style": "witty",
                "joke_frequency": 0.4,
                "self_deprecating": True,
                "uses_references": [],
                "pun_usage": 0.3,
            },
            interaction_style={
                "listening_style": "active",
                "question_asking": "moderate",
                "validation_patterns": ["makes sense"],
                "conflict_handling": "diplomatic",
                "advice_giving": "when_asked",
            },
            training_metadata={
                "data_sources": [],
                "sample_size": 0,
                "confidence_score": 0.0,
                "base_model": "Qwen/Qwen2.5-7B-Instruct",
            },
        )

    def test_build_prompt(self, sample_persona):
        """Test building a full prompt."""
        builder = PromptBuilder()
        prompt = builder.build(sample_persona)

        assert "Test Persona" in prompt
        assert "A test persona for prompt building" in prompt
        assert "cheerful" in prompt
        assert "witty" in prompt
        assert "AI" in prompt
        assert "coding" in prompt

    def test_build_compact_prompt(self, sample_persona):
        """Test building a compact prompt."""
        builder = PromptBuilder()
        prompt = builder.build_compact(sample_persona)

        assert "Test Persona" in prompt
        assert len(prompt) < len(builder.build(sample_persona))

    def test_build_training_prompt(self, sample_persona):
        """Test building a training-optimized prompt."""
        builder = PromptBuilder()
        prompt = builder.build_for_training(sample_persona)

        assert "Test Persona" in prompt
        assert "Stay in character" in prompt

    def test_convenience_function(self, sample_persona):
        """Test the convenience function."""
        prompt = build_system_prompt(sample_persona)
        assert len(prompt) > 0

        compact = build_system_prompt(sample_persona, compact=True)
        assert len(compact) < len(prompt)


class TestPersonaCache:
    """Tests for the PersonaCache class."""

    @pytest.fixture
    def cache(self, tmp_path):
        """Create a cache with temporary directories."""
        personas_dir = tmp_path / "personas"
        adapters_dir = tmp_path / "adapters"
        personas_dir.mkdir()
        adapters_dir.mkdir()
        
        return PersonaCache(
            max_adapters=2,
            personas_dir=str(personas_dir),
            adapters_dir=str(adapters_dir),
        )

    @pytest.fixture
    def sample_persona_file(self, tmp_path):
        """Create a sample persona YAML file."""
        personas_dir = tmp_path / "personas"
        personas_dir.mkdir(exist_ok=True)
        
        yaml_content = """
persona:
  id: "cached-persona"
  name: "Cached Persona"
  version: "1.0.0"
  description: "A persona for caching tests"
  created_at: "2026-02-23T08:00:00Z"
  updated_at: "2026-02-23T08:00:00Z"
  speech_patterns:
    sentence_length: {avg: 10, min: 3, max: 20}
    punctuation_style: "moderate"
    emoji_usage: "sparse"
    greeting_style: "casual"
    signoff_style: "none"
    filler_words: []
    contractions: true
    capitalization: "standard"
  vocabulary_preferences:
    preferred_words: []
    avoided_words: []
    technical_level: "conversational"
    slang_usage: "moderate"
    domain_specific_terms: []
  response_timing:
    avg_response_time: 2.0
    thinking_indicators: []
    immediate_responses: []
    delayed_responses: []
  emotional_tone:
    baseline_mood: "neutral"
    emotional_range: "moderate"
    empathy_level: 0.5
    humor_integration: 0.5
    formality_scale: 0.5
    enthusiasm_markers: []
    concern_markers: []
  recurring_topics:
    interests: []
    expertise_areas: []
    anecdotes: []
    questions_they_ask: []
  humor_style:
    primary_style: "none"
    joke_frequency: 0.0
    self_deprecating: false
    uses_references: []
    pun_usage: 0.0
  interaction_style:
    listening_style: "active"
    question_asking: "moderate"
    validation_patterns: []
    conflict_handling: "diplomatic"
    advice_giving: "when_asked"
  training_metadata:
    data_sources: []
    sample_size: 0
    confidence_score: 0.0
    base_model: "Qwen/Qwen2.5-7B-Instruct"
"""
        yaml_file = personas_dir / "cached-persona.yaml"
        yaml_file.write_text(yaml_content)
        
        return yaml_file

    def test_prompt_caching(self, cache, sample_persona_file):
        """Test that prompts are cached."""
        # First call (loads from file)
        prompt1, time1 = cache.get_prompt("cached-persona")
        
        # Second call (from cache)
        prompt2, time2 = cache.get_prompt("cached-persona")
        
        assert prompt1 == prompt2
        assert time2 < time1  # Should be faster from cache

    def test_prompt_cache_performance(self, cache, sample_persona_file):
        """Test that prompt loading meets performance requirements."""
        # Warm up
        cache.get_prompt("cached-persona")
        
        # Measure cached access
        prompt, load_time = cache.get_prompt("cached-persona")
        
        # Should be < 10ms for prompt mode
        assert load_time < 10, f"Prompt load time {load_time}ms exceeds 10ms target"

    def test_adapter_caching_lru(self, cache):
        """Test LRU eviction for adapters."""
        # Preload 2 adapters (max capacity)
        cache.preload_adapter("persona1", "/path/to/adapter1")
        cache.preload_adapter("persona2", "/path/to/adapter2")
        
        # Add third adapter (should evict first)
        cache.preload_adapter("persona3", "/path/to/adapter3")
        
        # Check cache state
        adapter1, _ = cache.get_adapter("persona1")
        adapter2, _ = cache.get_adapter("persona2")
        adapter3, _ = cache.get_adapter("persona3")
        
        assert adapter1 is None  # Evicted
        assert adapter2 == "/path/to/adapter2"
        assert adapter3 == "/path/to/adapter3"

    def test_cache_stats(self, cache, sample_persona_file):
        """Test cache statistics."""
        cache.get_prompt("cached-persona")
        cache.get_prompt("cached-persona")
        cache.get_prompt("nonexistent")
        
        stats = cache.get_stats()
        
        assert "prompt_cache" in stats
        assert stats["prompt_cache"]["hits"] >= 1
        assert stats["prompt_cache"]["misses"] >= 1

    def test_clear_cache(self, cache, sample_persona_file):
        """Test clearing the cache."""
        cache.get_prompt("cached-persona")
        cache.preload_adapter("test", "/path/to/adapter")
        
        cache.clear_all()
        
        stats = cache.get_stats()
        assert stats["prompt_cache"]["size"] == 0
        assert stats["adapter_cache"]["size"] == 0


class TestLRUCache:
    """Tests for the LRUCache class."""

    def test_basic_operations(self):
        """Test basic get/put operations."""
        cache = LRUCache(max_size=3)
        
        cache.put("key1", "value1")
        cache.put("key2", "value2")
        
        assert cache.get("key1") == "value1"
        assert cache.get("key2") == "value2"
        assert cache.get("key3") is None

    def test_lru_eviction(self):
        """Test LRU eviction policy."""
        cache = LRUCache(max_size=2)
        
        cache.put("key1", "value1")
        cache.put("key2", "value2")
        cache.put("key3", "value3")  # Should evict key1
        
        assert cache.get("key1") is None
        assert cache.get("key2") == "value2"
        assert cache.get("key3") == "value3"

    def test_access_updates_order(self):
        """Test that accessing an item updates its LRU order."""
        cache = LRUCache(max_size=2)
        
        cache.put("key1", "value1")
        cache.put("key2", "value2")
        cache.get("key1")  # Access key1
        cache.put("key3", "value3")  # Should evict key2, not key1
        
        assert cache.get("key1") == "value1"
        assert cache.get("key2") is None
        assert cache.get("key3") == "value3"

    def test_remove(self):
        """Test removing items."""
        cache = LRUCache(max_size=3)
        
        cache.put("key1", "value1")
        result = cache.remove("key1")
        
        assert result is True
        assert cache.get("key1") is None
        assert cache.remove("key1") is False

    def test_clear(self):
        """Test clearing the cache."""
        cache = LRUCache(max_size=3)
        
        cache.put("key1", "value1")
        cache.put("key2", "value2")
        cache.clear()
        
        assert len(cache) == 0
        assert cache.get("key1") is None

    def test_contains(self):
        """Test __contains__ method."""
        cache = LRUCache(max_size=3)
        
        cache.put("key1", "value1")
        
        assert "key1" in cache
        assert "key2" not in cache

    def test_length(self):
        """Test __len__ method."""
        cache = LRUCache(max_size=3)
        
        assert len(cache) == 0
        
        cache.put("key1", "value1")
        assert len(cache) == 1
        
        cache.put("key2", "value2")
        assert len(cache) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

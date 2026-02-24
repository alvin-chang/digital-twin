"""
LRU cache for persona adapters and prompts.
Ensures fast persona switching with efficient memory usage.
"""
import time
from collections import OrderedDict
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from threading import Lock

from .loader import PersonaLoader
from .prompt_builder import PromptBuilder


class LRUCache:
    """Thread-safe LRU cache implementation."""

    def __init__(self, max_size: int = 3):
        """
        Initialize the LRU cache.

        Args:
            max_size: Maximum number of items to cache.
        """
        self.max_size = max_size
        self.cache: OrderedDict = OrderedDict()
        self.lock = Lock()

    def get(self, key: str) -> Optional[Any]:
        """
        Get an item from the cache.

        Args:
            key: Cache key.

        Returns:
            Cached value, or None if not found.
        """
        with self.lock:
            if key not in self.cache:
                return None

            # Move to end (most recently used)
            self.cache.move_to_end(key)
            return self.cache[key]

    def put(self, key: str, value: Any):
        """
        Put an item in the cache.

        Args:
            key: Cache key.
            value: Value to cache.
        """
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
                self.cache[key] = value
            else:
                if len(self.cache) >= self.max_size:
                    # Remove least recently used
                    self.cache.popitem(last=False)
                self.cache[key] = value

    def remove(self, key: str) -> bool:
        """
        Remove an item from the cache.

        Args:
            key: Cache key.

        Returns:
            True if removed, False if not found.
        """
        with self.lock:
            if key in self.cache:
                del self.cache[key]
                return True
            return False

    def clear(self):
        """Clear all items from the cache."""
        with self.lock:
            self.cache.clear()

    def __len__(self) -> int:
        """Return number of items in cache."""
        return len(self.cache)

    def __contains__(self, key: str) -> bool:
        """Check if key is in cache."""
        return key in self.cache


class PersonaCache:
    """
    Cache for persona adapters and prompts.
    Implements LRU eviction for adapters to manage memory.
    """

    def __init__(
        self,
        max_adapters: int = 3,
        personas_dir: str = None,
        adapters_dir: str = None,
    ):
        """
        Initialize the persona cache.

        Args:
            max_adapters: Maximum number of LoRA adapters to keep in memory.
            personas_dir: Directory containing persona YAML files.
            adapters_dir: Directory containing LoRA adapters.
        """
        self.adapter_cache = LRUCache(max_size=max_adapters)
        self.prompt_cache: Dict[str, str] = {}
        self.persona_loader = PersonaLoader(personas_dir)
        self.prompt_builder = PromptBuilder()

        if adapters_dir:
            self.adapters_dir = Path(adapters_dir)
        else:
            self.adapters_dir = Path(__file__).parent.parent / "adapters"

        # Performance metrics
        self.stats = {
            "prompt_hits": 0,
            "prompt_misses": 0,
            "adapter_hits": 0,
            "adapter_misses": 0,
            "adapter_loads": 0,
        }

    def get_prompt(self, persona_id: str, compact: bool = False) -> Tuple[str, float]:
        """
        Get the system prompt for a persona.

        Args:
            persona_id: The persona ID.
            compact: Whether to use compact prompt format.

        Returns:
            Tuple of (prompt, load_time_ms).
        """
        start_time = time.perf_counter()

        cache_key = f"{persona_id}_{'compact' if compact else 'full'}"

        if cache_key in self.prompt_cache:
            self.stats["prompt_hits"] += 1
            prompt = self.prompt_cache[cache_key]
        else:
            self.stats["prompt_misses"] += 1
            persona = self.persona_loader.load(persona_id)
            if compact:
                prompt = self.prompt_builder.build_compact(persona)
            else:
                prompt = self.prompt_builder.build(persona)
            self.prompt_cache[cache_key] = prompt

        load_time_ms = (time.perf_counter() - start_time) * 1000
        return prompt, load_time_ms

    def get_adapter(self, persona_id: str) -> Tuple[Optional[Any], float]:
        """
        Get a LoRA adapter for a persona.

        Args:
            persona_id: The persona ID.

        Returns:
            Tuple of (adapter_path or None, load_time_ms).
            Note: Returns path string, not loaded model (model loading handled by inference engine).
        """
        start_time = time.perf_counter()

        if persona_id in self.adapter_cache:
            self.stats["adapter_hits"] += 1
            adapter_path = self.adapter_cache.get(persona_id)
        else:
            self.stats["adapter_misses"] += 1

            # Try to get adapter path from persona config
            try:
                persona = self.persona_loader.load(persona_id)
                adapter_path = None

                if persona.training_metadata.lora_adapter_path:
                    potential_path = self.adapters_dir / persona.training_metadata.lora_adapter_path
                    if potential_path.exists():
                        adapter_path = str(potential_path)

                if adapter_path:
                    self.adapter_cache.put(persona_id, adapter_path)
                    self.stats["adapter_loads"] += 1
                else:
                    # No adapter available
                    pass

            except FileNotFoundError:
                adapter_path = None

        load_time_ms = (time.perf_counter() - start_time) * 1000
        return adapter_path, load_time_ms

    def preload_adapter(self, persona_id: str, adapter_path: str):
        """
        Preload an adapter into the cache.

        Args:
            persona_id: The persona ID.
            adapter_path: Path to the adapter directory.
        """
        self.adapter_cache.put(persona_id, adapter_path)
        self.stats["adapter_loads"] += 1

    def remove_adapter(self, persona_id: str) -> bool:
        """
        Remove an adapter from the cache.

        Args:
            persona_id: The persona ID.

        Returns:
            True if removed, False if not found.
        """
        return self.adapter_cache.remove(persona_id)

    def remove_prompt(self, persona_id: str):
        """
        Remove prompts for a persona from the cache.

        Args:
            persona_id: The persona ID.
        """
        for key in list(self.prompt_cache.keys()):
            if key.startswith(f"{persona_id}_"):
                del self.prompt_cache[key]

    def clear_prompts(self):
        """Clear all cached prompts."""
        self.prompt_cache.clear()

    def clear_adapters(self):
        """Clear all cached adapters."""
        self.adapter_cache.clear()

    def clear_all(self):
        """Clear all caches."""
        self.clear_prompts()
        self.clear_adapters()

    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache performance statistics.

        Returns:
            Dict with cache statistics.
        """
        total_prompt_requests = self.stats["prompt_hits"] + self.stats["prompt_misses"]
        total_adapter_requests = self.stats["adapter_hits"] + self.stats["adapter_misses"]

        return {
            "prompt_cache": {
                "size": len(self.prompt_cache),
                "hits": self.stats["prompt_hits"],
                "misses": self.stats["prompt_misses"],
                "hit_rate": self.stats["prompt_hits"] / total_prompt_requests if total_prompt_requests > 0 else 0,
            },
            "adapter_cache": {
                "size": len(self.adapter_cache),
                "max_size": self.adapter_cache.max_size,
                "hits": self.stats["adapter_hits"],
                "misses": self.stats["adapter_misses"],
                "loads": self.stats["adapter_loads"],
                "hit_rate": self.stats["adapter_hits"] / total_adapter_requests if total_adapter_requests > 0 else 0,
            },
        }


# Global cache instance (for use in FastAPI app)
_persona_cache: Optional[PersonaCache] = None


def get_persona_cache(
    max_adapters: int = 3,
    personas_dir: str = None,
    adapters_dir: str = None,
) -> PersonaCache:
    """
    Get or create the global persona cache instance.

    Args:
        max_adapters: Maximum adapters to cache.
        personas_dir: Personas directory.
        adapters_dir: Adapters directory.

    Returns:
        PersonaCache instance.
    """
    global _persona_cache
    if _persona_cache is None:
        _persona_cache = PersonaCache(max_adapters, personas_dir, adapters_dir)
    return _persona_cache

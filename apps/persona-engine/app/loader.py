"""
YAML persona schema loader and validator.
"""
import yaml
import os
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

from .models import PersonaConfig


class PersonaLoader:
    """Load and validate persona configurations from YAML files."""

    def __init__(self, personas_dir: str = None):
        """
        Initialize the persona loader.

        Args:
            personas_dir: Directory containing persona YAML files.
                         Defaults to ./personas relative to this module.
        """
        if personas_dir is None:
            self.personas_dir = Path(__file__).parent.parent / "personas"
        else:
            self.personas_dir = Path(personas_dir)

        self.personas_dir.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, PersonaConfig] = {}

    def load(self, persona_id: str) -> PersonaConfig:
        """
        Load a persona configuration by ID.

        Args:
            persona_id: The unique identifier of the persona.

        Returns:
            Validated PersonaConfig object.

        Raises:
            FileNotFoundError: If persona file doesn't exist.
            ValidationError: If persona config is invalid.
        """
        # Check cache first
        if persona_id in self._cache:
            return self._cache[persona_id]

        # Try to find the persona file
        persona_file = self.personas_dir / f"{persona_id}.yaml"
        if not persona_file.exists():
            # Try with .yml extension
            persona_file = self.personas_dir / f"{persona_id}.yml"

        if not persona_file.exists():
            raise FileNotFoundError(
                f"Persona '{persona_id}' not found. "
                f"Looked in: {self.personas_dir}"
            )

        # Load and parse YAML
        with open(persona_file, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        # Validate and create PersonaConfig
        persona = self._validate_and_create(data, persona_file)

        # Cache it
        self._cache[persona_id] = persona

        return persona

    def load_from_path(self, file_path: str) -> PersonaConfig:
        """
        Load a persona from a specific file path.

        Args:
            file_path: Full path to the YAML file.

        Returns:
            Validated PersonaConfig object.
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Persona file not found: {file_path}")

        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        return self._validate_and_create(data, path)

    def save(self, persona: PersonaConfig) -> str:
        """
        Save a persona configuration to YAML.

        Args:
            persona: The PersonaConfig to save.

        Returns:
            Path to the saved file.
        """
        file_path = self.personas_dir / f"{persona.id}.yaml"

        # Convert to dict, handling datetime serialization
        data = persona.model_dump(mode='json')

        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

        # Update cache
        self._cache[persona.id] = persona

        return str(file_path)

    def delete(self, persona_id: str) -> bool:
        """
        Delete a persona configuration.

        Args:
            persona_id: The ID of the persona to delete.

        Returns:
            True if deleted, False if not found.
        """
        file_path = self.personas_dir / f"{persona_id}.yaml"
        if not file_path.exists():
            file_path = self.personas_dir / f"{persona_id}.yml"

        if file_path.exists():
            file_path.unlink()
            # Remove from cache
            self._cache.pop(persona_id, None)
            return True

        return False

    def list_personas(self) -> list[str]:
        """
        List all available persona IDs.

        Returns:
            List of persona IDs.
        """
        personas = []
        for ext in ['*.yaml', '*.yml']:
            for file in self.personas_dir.glob(ext):
                personas.append(file.stem)
        return sorted(set(personas))

    def exists(self, persona_id: str) -> bool:
        """Check if a persona exists."""
        return (
            (self.personas_dir / f"{persona_id}.yaml").exists() or
            (self.personas_dir / f"{persona_id}.yml").exists()
        )

    def clear_cache(self):
        """Clear the in-memory cache."""
        self._cache.clear()

    def _validate_and_create(self, data: Dict[str, Any], source_file: Path) -> PersonaConfig:
        """
        Validate raw data and create a PersonaConfig.

        Args:
            data: Raw dictionary from YAML.
            source_file: Path to source file for error messages.

        Returns:
            Validated PersonaConfig.

        Raises:
            ValueError: If validation fails.
        """
        try:
            # Handle nested 'persona' key if present
            if 'persona' in data:
                data = data['persona']

            # Parse datetime strings
            if isinstance(data.get('created_at'), str):
                data['created_at'] = datetime.fromisoformat(data['created_at'].replace('Z', '+00:00'))
            if isinstance(data.get('updated_at'), str):
                data['updated_at'] = datetime.fromisoformat(data['updated_at'].replace('Z', '+00:00'))
            if data.get('training_metadata', {}).get('last_trained'):
                lt = data['training_metadata']['last_trained']
                if isinstance(lt, str):
                    data['training_metadata']['last_trained'] = datetime.fromisoformat(lt.replace('Z', '+00:00'))

            return PersonaConfig(**data)

        except Exception as e:
            raise ValueError(f"Invalid persona config in {source_file}: {str(e)}")

    def get_adapter_path(self, persona_id: str) -> Optional[str]:
        """
        Get the LoRA adapter path for a persona if it exists.

        Args:
            persona_id: The persona ID.

        Returns:
            Path to adapter directory, or None if not found.
        """
        persona = self.load(persona_id)
        if persona.training_metadata.lora_adapter_path:
            adapter_path = Path(__file__).parent.parent / "adapters" / persona.training_metadata.lora_adapter_path
            if adapter_path.exists():
                return str(adapter_path)
        return None


# Convenience function
def load_persona(persona_id: str, personas_dir: str = None) -> PersonaConfig:
    """Load a persona by ID."""
    loader = PersonaLoader(personas_dir)
    return loader.load(persona_id)

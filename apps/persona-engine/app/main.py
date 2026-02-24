"""
Persona Engine FastAPI Service.
Provides REST API for persona management, training, and loading.
"""
import os
import asyncio
import uuid
import time
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .models import (
    PersonaConfig,
    PersonaCreate,
    PersonaUpdate,
    PersonaResponse,
    TrainRequest,
    TrainResponse,
    LoadRequest,
    LoadResponse,
)
from .loader import PersonaLoader
from .prompt_builder import PromptBuilder
from .conversation_generator import ConversationGenerator
from .dataset_formatter import DatasetFormatter
from .qlora_trainer import QLoRATrainer, TrainingConfig
from .cache import get_persona_cache, PersonaCache


# Global state
training_jobs: Dict[str, Dict[str, Any]] = {}
persona_cache: Optional[PersonaCache] = None
persona_loader: Optional[PersonaLoader] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global persona_cache, persona_loader

    # Startup
    personas_dir = os.getenv("PERSONAS_DIR", "./personas")
    adapters_dir = os.getenv("ADAPTERS_DIR", "./adapters")

    persona_loader = PersonaLoader(personas_dir)
    persona_cache = get_persona_cache(
        max_adapters=int(os.getenv("MAX_CACHED_ADAPTERS", "3")),
        personas_dir=personas_dir,
        adapters_dir=adapters_dir,
    )

    yield

    # Shutdown
    if persona_cache:
        persona_cache.clear_all()


app = FastAPI(
    title="Persona Engine",
    description="API for managing, training, and loading LLM personas",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Helper functions
def get_loader() -> PersonaLoader:
    """Get the persona loader instance."""
    if persona_loader is None:
        raise HTTPException(status_code=500, detail="Persona loader not initialized")
    return persona_loader


def get_cache() -> PersonaCache:
    """Get the persona cache instance."""
    if persona_cache is None:
        raise HTTPException(status_code=500, detail="Persona cache not initialized")
    return persona_cache


# Persona CRUD Endpoints

@app.get("/personas", response_model=List[PersonaResponse])
async def list_personas():
    """List all available personas."""
    loader = get_loader()
    persona_ids = loader.list_personas()

    responses = []
    for pid in persona_ids:
        try:
            persona = loader.load(pid)
            has_adapter = loader.get_adapter_path(pid) is not None

            responses.append(PersonaResponse(
                id=persona.id,
                name=persona.name,
                version=persona.version,
                description=persona.description,
                created_at=persona.created_at,
                updated_at=persona.updated_at,
                has_lora_adapter=has_adapter,
                config_summary={
                    "speech_patterns": {
                        "greeting_style": persona.speech_patterns.greeting_style,
                        "punctuation_style": persona.speech_patterns.punctuation_style.value,
                    },
                    "emotional_tone": {
                        "baseline_mood": persona.emotional_tone.baseline_mood.value,
                        "formality_scale": persona.emotional_tone.formality_scale,
                    },
                },
            ))
        except Exception as e:
            # Skip invalid personas
            continue

    return responses


@app.get("/personas/{persona_id}", response_model=PersonaConfig)
async def get_persona(persona_id: str):
    """Get a specific persona configuration."""
    loader = get_loader()
    try:
        return loader.load(persona_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Persona '{persona_id}' not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/personas", response_model=PersonaResponse, status_code=201)
async def create_persona(persona: PersonaCreate):
    """Create a new persona."""
    loader = get_loader()

    # Check if already exists
    if loader.exists(persona.id):
        raise HTTPException(status_code=409, detail=f"Persona '{persona.id}' already exists")

    # Build full config from the create request
    from datetime import datetime

    # Use defaults for missing fields
    config_data = persona.config or {}

    # Create minimal valid config
    full_config = {
        "id": persona.id,
        "name": persona.name,
        "version": persona.version,
        "description": persona.description,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
        "speech_patterns": config_data.get("speech_patterns", {
            "sentence_length": {"avg": 12, "min": 3, "max": 35},
            "punctuation_style": "moderate",
            "emoji_usage": "sparse",
            "greeting_style": "casual",
            "signoff_style": "none",
            "filler_words": [],
            "contractions": True,
            "capitalization": "standard",
        }),
        "vocabulary_preferences": config_data.get("vocabulary_preferences", {
            "preferred_words": [],
            "avoided_words": [],
            "technical_level": "conversational",
            "slang_usage": "moderate",
            "domain_specific_terms": [],
        }),
        "response_timing": config_data.get("response_timing", {
            "avg_response_time": 2.5,
            "thinking_indicators": [],
            "immediate_responses": [],
            "delayed_responses": [],
        }),
        "emotional_tone": config_data.get("emotional_tone", {
            "baseline_mood": "neutral",
            "emotional_range": "moderate",
            "empathy_level": 0.5,
            "humor_integration": 0.5,
            "formality_scale": 0.5,
            "enthusiasm_markers": [],
            "concern_markers": [],
        }),
        "recurring_topics": config_data.get("recurring_topics", {
            "interests": [],
            "expertise_areas": [],
            "anecdotes": [],
            "questions_they_ask": [],
        }),
        "humor_style": config_data.get("humor_style", {
            "primary_style": "none",
            "joke_frequency": 0.0,
            "self_deprecating": False,
            "uses_references": [],
            "pun_usage": 0.0,
        }),
        "interaction_style": config_data.get("interaction_style", {
            "listening_style": "active",
            "question_asking": "moderate",
            "validation_patterns": [],
            "conflict_handling": "diplomatic",
            "advice_giving": "when_asked",
        }),
        "training_metadata": config_data.get("training_metadata", {
            "data_sources": [],
            "sample_size": 0,
            "confidence_score": 0.0,
            "base_model": "Qwen/Qwen2.5-7B-Instruct",
        }),
    }

    # Validate and create
    try:
        persona_config = PersonaConfig(**full_config)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid persona config: {str(e)}")

    # Save
    loader.save(persona_config)

    return PersonaResponse(
        id=persona_config.id,
        name=persona_config.name,
        version=persona_config.version,
        description=persona_config.description,
        created_at=persona_config.created_at,
        updated_at=persona_config.updated_at,
        has_lora_adapter=False,
        config_summary={},
    )


@app.put("/personas/{persona_id}", response_model=PersonaResponse)
async def update_persona(persona_id: str, update: PersonaUpdate):
    """Update an existing persona."""
    loader = get_loader()

    try:
        persona = loader.load(persona_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Persona '{persona_id}' not found")

    # Apply updates
    if update.name is not None:
        persona.name = update.name
    if update.version is not None:
        persona.version = update.version
    if update.description is not None:
        persona.description = update.description
    if update.config is not None:
        # Update nested fields from config
        from datetime import datetime
        persona.updated_at = datetime.utcnow()

    # Save
    loader.save(persona)

    return PersonaResponse(
        id=persona.id,
        name=persona.name,
        version=persona.version,
        description=persona.description,
        created_at=persona.created_at,
        updated_at=persona.updated_at,
        has_lora_adapter=loader.get_adapter_path(persona_id) is not None,
        config_summary={},
    )


@app.delete("/personas/{persona_id}", status_code=204)
async def delete_persona(persona_id: str):
    """Delete a persona."""
    loader = get_loader()
    cache = get_cache()

    if not loader.exists(persona_id):
        raise HTTPException(status_code=404, detail=f"Persona '{persona_id}' not found")

    loader.delete(persona_id)
    cache.remove_adapter(persona_id)
    cache.remove_prompt(persona_id)


# Prompt Generation Endpoint

@app.get("/personas/{persona_id}/prompt")
async def get_persona_prompt(
    persona_id: str,
    compact: bool = Query(False, description="Use compact prompt format"),
):
    """Get the system prompt for a persona."""
    cache = get_cache()

    try:
        prompt, load_time_ms = cache.get_prompt(persona_id, compact=compact)
        return {
            "persona_id": persona_id,
            "prompt": prompt,
            "load_time_ms": load_time_ms,
            "compact": compact,
        }
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Persona '{persona_id}' not found")


# Training Endpoints

@app.post("/train", response_model=TrainResponse)
async def start_training(request: TrainRequest, background_tasks: BackgroundTasks):
    """Start a persona fine-tuning job."""
    loader = get_loader()
    cache = get_cache()

    # Check persona exists
    try:
        persona = loader.load(request.persona_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Persona '{request.persona_id}' not found")

    # Check training data exists
    train_data_path = Path(__file__).parent.parent / "training_data" / "processed" / f"{request.persona_id}_train.jsonl"
    val_data_path = Path(__file__).parent.parent / "training_data" / "processed" / f"{request.persona_id}_val.jsonl"

    if not train_data_path.exists():
        raise HTTPException(
            status_code=400,
            detail=f"Training data not found. Generate it first using /generate-data endpoint."
        )

    # Create job
    job_id = str(uuid.uuid4())
    training_jobs[job_id] = {
        "persona_id": request.persona_id,
        "status": "pending",
        "started_at": None,
        "completed_at": None,
        "adapter_path": None,
        "error": None,
    }

    # Start training in background
    async def run_training():
        training_jobs[job_id]["status"] = "running"
        training_jobs[job_id]["started_at"] = time.time()

        try:
            config = TrainingConfig(
                base_model=request.base_model,
                epochs=request.epochs,
                batch_size=request.batch_size,
                learning_rate=request.learning_rate,
                max_seq_length=request.max_seq_length,
                use_4bit=request.use_4bit,
            )

            trainer = QLoRATrainer(config)
            adapter_path = trainer.train(
                str(train_data_path),
                str(val_data_path) if val_data_path.exists() else None,
                request.persona_id,
            )

            training_jobs[job_id]["status"] = "completed"
            training_jobs[job_id]["adapter_path"] = adapter_path
            training_jobs[job_id]["completed_at"] = time.time()

            # Update persona config with adapter path
            adapter_rel_path = Path(adapter_path).name
            persona.training_metadata.lora_adapter_path = adapter_rel_path
            persona.training_metadata.last_trained = None  # Will be set by trainer
            loader.save(persona)

            # Preload adapter into cache
            cache.preload_adapter(request.persona_id, adapter_path)

        except Exception as e:
            training_jobs[job_id]["status"] = "failed"
            training_jobs[job_id]["error"] = str(e)
            training_jobs[job_id]["completed_at"] = time.time()

    background_tasks.add_task(run_training)

    return TrainResponse(
        job_id=job_id,
        persona_id=request.persona_id,
        status="pending",
        message="Training job started",
        estimated_time_minutes=request.epochs * 30,  # Rough estimate
    )


@app.get("/train/{job_id}")
async def get_training_status(job_id: str):
    """Get the status of a training job."""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")

    job = training_jobs[job_id]

    response = {
        "job_id": job_id,
        "persona_id": job["persona_id"],
        "status": job["status"],
    }

    if job["started_at"]:
        response["started_at"] = job["started_at"]

    if job["completed_at"]:
        response["completed_at"] = job["completed_at"]
        response["duration_seconds"] = job["completed_at"] - job["started_at"]

    if job["adapter_path"]:
        response["adapter_path"] = job["adapter_path"]

    if job["error"]:
        response["error"] = job["error"]

    return response


# Data Generation Endpoint

@app.post("/generate-data")
async def generate_training_data(
    persona_id: str,
    count: int = Query(100, ge=10, le=1000, description="Number of conversations to generate"),
    seed: Optional[int] = Query(None, description="Random seed for reproducibility"),
):
    """Generate synthetic training data for a persona."""
    loader = get_loader()

    try:
        persona = loader.load(persona_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Persona '{persona_id}' not found")

    # Generate conversations
    generator = ConversationGenerator(persona, seed=seed)
    conversations = generator.generate_batch(count)

    # Format and save
    formatter = DatasetFormatter()
    paths = formatter.save_split_datasets(
        conversations,
        base_filename=persona_id,
        val_ratio=0.1,
        format_type="standard",
    )

    # Get statistics
    stats = formatter.get_statistics(conversations)

    return {
        "persona_id": persona_id,
        "conversations_generated": count,
        "files": paths,
        "statistics": stats,
    }


# Load/Switch Persona Endpoint

@app.post("/load", response_model=LoadResponse)
async def load_persona(request: LoadRequest):
    """
    Load/switch to a persona.

    Modes:
    - prompt: Load system prompt only (fastest, <10ms)
    - lora: Load LoRA adapter (slower, 500-2000ms)
    - hybrid: Load both prompt and adapter
    """
    cache = get_cache()
    loader = get_loader()

    start_time = time.perf_counter()

    # Check persona exists
    try:
        persona = loader.load(request.persona_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Persona '{request.persona_id}' not found")

    result = {
        "persona_id": request.persona_id,
        "mode": request.mode,
        "status": "success",
        "load_time_ms": 0,
        "message": "",
    }

    messages = []

    if request.mode in ["prompt", "hybrid"]:
        prompt, prompt_time = cache.get_prompt(request.persona_id)
        messages.append(f"Prompt loaded in {prompt_time:.2f}ms")

    if request.mode in ["lora", "hybrid"]:
        adapter_path, adapter_time = cache.get_adapter(request.persona_id)
        if adapter_path:
            messages.append(f"Adapter loaded in {adapter_time:.2f}ms")
        else:
            if request.mode == "lora":
                raise HTTPException(
                    status_code=400,
                    detail=f"No LoRA adapter found for persona '{request.persona_id}'"
                )
            messages.append("No adapter available, using prompt-only mode")

    total_time = (time.perf_counter() - start_time) * 1000
    result["load_time_ms"] = total_time
    result["message"] = "; ".join(messages)

    # Verify performance constraints
    if request.mode == "prompt" and total_time > 10:
        result["message"] += " [WARNING: Exceeded 10ms target]"
    elif request.mode == "lora" and total_time > 2000:
        result["message"] += " [WARNING: Exceeded 2s target]"

    return LoadResponse(**result)


# Cache Management Endpoints

@app.get("/cache/stats")
async def get_cache_stats():
    """Get cache performance statistics."""
    cache = get_cache()
    return cache.get_stats()


@app.delete("/cache", status_code=204)
async def clear_cache():
    """Clear all cached personas and adapters."""
    cache = get_cache()
    cache.clear_all()
    return {}


# Health Check

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": time.time(),
    }


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "Persona Engine",
        "version": "1.0.0",
        "endpoints": {
            "personas": "/personas",
            "train": "/train",
            "load": "/load",
            "generate-data": "/generate-data",
            "cache": "/cache",
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

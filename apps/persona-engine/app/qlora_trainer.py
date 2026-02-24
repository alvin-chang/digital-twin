"""
QLoRA fine-tuning script using PEFT + Transformers.
Optimized for 16GB VRAM with 4-bit quantization.
"""
import os
import json
import torch
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime

from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
    Trainer,
    DataCollatorForLanguageModeling,
    BitsAndBytesConfig,
)
from peft import (
    LoraConfig,
    PeftModel,
    get_peft_model,
    prepare_model_for_kbit_training,
    TaskType,
)
from datasets import load_dataset


@dataclass
class TrainingConfig:
    """Configuration for QLoRA training."""

    # Model settings
    base_model: str = "Qwen/Qwen2.5-7B-Instruct"
    adapter_output_dir: str = "./adapters"
    
    # Training hyperparameters
    epochs: int = 3
    batch_size: int = 4
    gradient_accumulation_steps: int = 4
    learning_rate: float = 2e-4
    max_seq_length: int = 512
    warmup_ratio: float = 0.03
    weight_decay: float = 0.01
    
    # LoRA configuration
    lora_r: int = 64
    lora_alpha: int = 128
    lora_dropout: float = 0.05
    lora_target_modules: Optional[List[str]] = None
    
    # Quantization
    use_4bit: bool = True
    bnb_4bit_compute_dtype: str = "float16"
    bnb_4bit_quant_type: str = "nf4"
    use_nested_quant: bool = False
    
    # Optimization
    fp16: bool = True
    bf16: bool = False
    gradient_checkpointing: bool = True
    
    # Logging
    logging_steps: int = 10
    save_steps: int = 100
    eval_steps: int = 100
    
    # Device
    device_map: str = "auto"


class QLoRATrainer:
    """QLoRA fine-tuning trainer for persona adaptation."""

    def __init__(self, config: TrainingConfig):
        """
        Initialize the trainer.

        Args:
            config: Training configuration.
        """
        self.config = config
        self.model = None
        self.tokenizer = None
        self.trainer = None

        # Set target modules based on model type
        if self.config.lora_target_modules is None:
            if "Qwen" in config.base_model or "qwen" in config.base_model:
                self.config.lora_target_modules = [
                    "q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj",
                ]
            elif "Llama" in config.base_model or "llama" in config.base_model:
                self.config.lora_target_modules = [
                    "q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj",
                ]
            else:
                # Default for most transformer models
                self.config.lora_target_modules = [
                    "query_proj", "key_proj", "value_proj", "output_proj",
                    "gate_proj", "up_proj", "down_proj",
                ]

    def load_model_and_tokenizer(self):
        """Load the base model and tokenizer with quantization."""
        print(f"Loading model: {self.config.base_model}")

        # Configure quantization
        if self.config.use_4bit:
            compute_dtype = getattr(torch, self.config.bnb_4bit_compute_dtype)
            quantization_config = BitsAndBytesConfig(
                load_in_4bit=self.config.use_4bit,
                bnb_4bit_quant_type=self.config.bnb_4bit_quant_type,
                bnb_4bit_compute_dtype=compute_dtype,
                bnb_4bit_use_double_quant=self.config.use_nested_quant,
            )
        else:
            quantization_config = None

        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.config.base_model,
            trust_remote_code=True,
            padding_side="right",
        )

        # Set pad token if not set
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        # Load model
        self.model = AutoModelForCausalLM.from_pretrained(
            self.config.base_model,
            quantization_config=quantization_config,
            device_map=self.config.device_map,
            trust_remote_code=True,
            torch_dtype=getattr(torch, self.config.bnb_4bit_compute_dtype),
        )

        # Prepare model for training
        if self.config.use_4bit:
            self.model = prepare_model_for_kbit_training(self.model)

        print(f"Model loaded successfully")
        print(f"Model dtype: {self.model.dtype}")
        print(f"Model device: {self.model.device}")

    def setup_peft(self):
        """Configure and apply LoRA adapters."""
        print("Setting up LoRA adapters...")

        lora_config = LoraConfig(
            r=self.config.lora_r,
            lora_alpha=self.config.lora_alpha,
            target_modules=self.config.lora_target_modules,
            lora_dropout=self.config.lora_dropout,
            bias="none",
            task_type=TaskType.CAUSAL_LM,
        )

        self.model = get_peft_model(self.model, lora_config)

        # Print trainable parameters
        trainable_params = sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        total_params = sum(p.numel() for p in self.model.parameters())
        print(f"Trainable parameters: {trainable_params:,} ({100 * trainable_params / total_params:.2f}%)")
        print(f"Total parameters: {total_params:,}")

    def load_dataset(self, train_path: str, val_path: Optional[str] = None):
        """
        Load training dataset from JSONL file.

        Args:
            train_path: Path to training JSONL file.
            val_path: Optional path to validation JSONL file.
        """
        print(f"Loading dataset from: {train_path}")

        # Load dataset
        dataset = load_dataset("json", data_files={"train": train_path})

        if val_path and Path(val_path).exists():
            val_dataset = load_dataset("json", data_files={"validation": val_path})
            dataset["validation"] = val_dataset["validation"]

        print(f"Training samples: {len(dataset['train'])}")
        if "validation" in dataset:
            print(f"Validation samples: {len(dataset['validation'])}")

        # Tokenize dataset
        def tokenize_function(examples):
            # Handle different formats
            if "messages" in examples:
                # Standard format with messages array
                texts = []
                for msgs in examples["messages"]:
                    # Concatenate all message contents
                    text = ""
                    for msg in msgs:
                        content = msg.get("content", "")
                        text += content + " "
                    texts.append(text.strip())
            elif "conversations" in examples:
                # ShareGPT format
                texts = []
                for convs in examples["conversations"]:
                    text = " ".join([c.get("value", "") for c in convs])
                    texts.append(text.strip())
            else:
                # Alpaca format
                texts = []
                for i in range(len(examples["instruction"])):
                    text = examples["instruction"][i] + " "
                    if examples.get("input") and examples["input"][i]:
                        text += examples["input"][i] + " "
                    text += examples["output"][i]
                    texts.append(text.strip())

            return self.tokenizer(
                texts,
                truncation=True,
                max_length=self.config.max_seq_length,
                padding="max_length",
            )

        tokenized_dataset = dataset.map(
            tokenize_function,
            batched=True,
            remove_columns=dataset["train"].column_names,
        )

        return tokenized_dataset

    def train(
        self,
        train_path: str,
        val_path: Optional[str] = None,
        persona_id: str = "persona",
    ) -> str:
        """
        Run the full training pipeline.

        Args:
            train_path: Path to training JSONL file.
            val_path: Optional path to validation JSONL file.
            persona_id: ID of the persona being trained.

        Returns:
            Path to the saved adapter.
        """
        # Load model and tokenizer
        self.load_model_and_tokenizer()

        # Setup LoRA
        self.setup_peft()

        # Load dataset
        dataset = self.load_dataset(train_path, val_path)

        # Data collator
        data_collator = DataCollatorForLanguageModeling(
            tokenizer=self.tokenizer,
            mlm=False,
        )

        # Training arguments
        output_dir = Path(self.config.adapter_output_dir) / f"{persona_id}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

        training_args = TrainingArguments(
            output_dir=str(output_dir),
            num_train_epochs=self.config.epochs,
            per_device_train_batch_size=self.config.batch_size,
            gradient_accumulation_steps=self.config.gradient_accumulation_steps,
            per_device_eval_batch_size=self.config.batch_size,
            learning_rate=self.config.learning_rate,
            warmup_ratio=self.config.warmup_ratio,
            weight_decay=self.config.weight_decay,
            logging_steps=self.config.logging_steps,
            save_steps=self.config.save_steps,
            eval_steps=self.config.eval_steps if val_path else None,
            evaluation_strategy="steps" if val_path else "no",
            fp16=self.config.fp16,
            bf16=self.config.bf16,
            gradient_checkpointing=self.config.gradient_checkpointing,
            optim="paged_adamw_32bit",
            lr_scheduler_type="cosine",
            save_total_limit=2,
            load_best_model_at_end=val_path is not None,
            report_to="none",  # Disable wandb/etc by default
        )

        # Create trainer
        self.trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=dataset["train"],
            eval_dataset=dataset.get("validation"),
            data_collator=data_collator,
        )

        # Train
        print("Starting training...")
        self.trainer.train()

        # Save adapter
        adapter_path = str(output_dir)
        self.model.save_pretrained(adapter_path)
        self.tokenizer.save_pretrained(adapter_path)

        print(f"Training complete! Adapter saved to: {adapter_path}")

        # Save training metadata
        metadata = {
            "persona_id": persona_id,
            "base_model": self.config.base_model,
            "training_config": {
                "epochs": self.config.epochs,
                "batch_size": self.config.batch_size,
                "learning_rate": self.config.learning_rate,
                "lora_r": self.config.lora_r,
                "lora_alpha": self.config.lora_alpha,
            },
            "trained_at": datetime.utcnow().isoformat() + "Z",
            "adapter_path": adapter_path,
        }

        metadata_path = Path(adapter_path) / "training_metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)

        return adapter_path

    def estimate_vram_usage(self) -> Dict[str, float]:
        """
        Estimate VRAM usage for the current configuration.

        Returns:
            Dict with VRAM estimates in GB.
        """
        # Rough estimates based on model size and config
        base_model_gb = 7 * 2  # 7B model, 2 bytes per param (fp16)

        if self.config.use_4bit:
            base_model_gb = 7 * 0.5  # 4-bit = 0.5 bytes per param

        # LoRA adapter overhead
        lora_overhead = self.config.lora_r * len(self.config.lora_target_modules) * 2 / 1e9

        # Activations and gradients (rough estimate)
        activation_overhead = base_model_gb * 0.3

        total = base_model_gb + lora_overhead + activation_overhead

        return {
            "base_model_gb": base_model_gb,
            "lora_overhead_gb": lora_overhead,
            "activation_overhead_gb": activation_overhead,
            "total_estimated_gb": total,
            "fits_16gb": total < 16,
            "fits_24gb": total < 24,
        }


def train_persona(
    persona_id: str,
    train_data_path: str,
    val_data_path: Optional[str] = None,
    base_model: str = "Qwen/Qwen2.5-7B-Instruct",
    output_dir: str = "./adapters",
    epochs: int = 3,
    batch_size: int = 4,
    learning_rate: float = 2e-4,
    use_4bit: bool = True,
) -> str:
    """
    Convenience function to train a persona adapter.

    Args:
        persona_id: Unique identifier for the persona.
        train_data_path: Path to training JSONL file.
        val_data_path: Optional path to validation JSONL file.
        base_model: Base model to fine-tune.
        output_dir: Directory to save adapter.
        epochs: Number of training epochs.
        batch_size: Training batch size.
        learning_rate: Learning rate.
        use_4bit: Whether to use 4-bit quantization.

    Returns:
        Path to saved adapter.
    """
    config = TrainingConfig(
        base_model=base_model,
        adapter_output_dir=output_dir,
        epochs=epochs,
        batch_size=batch_size,
        learning_rate=learning_rate,
        use_4bit=use_4bit,
    )

    trainer = QLoRATrainer(config)
    adapter_path = trainer.train(train_data_path, val_data_path, persona_id)

    return adapter_path

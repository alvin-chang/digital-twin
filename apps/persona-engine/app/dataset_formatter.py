"""
Instruction-tuning dataset formatter.
Converts conversations to JSONL format for model fine-tuning.
"""
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime


class DatasetFormatter:
    """Format conversations into instruction-tuning datasets."""

    def __init__(self, output_dir: str = None):
        """
        Initialize the dataset formatter.

        Args:
            output_dir: Directory for output files. Defaults to ./training_data/processed.
        """
        if output_dir is None:
            self.output_dir = Path(__file__).parent.parent / "training_data" / "processed"
        else:
            self.output_dir = Path(output_dir)

        self.output_dir.mkdir(parents=True, exist_ok=True)

    def format_conversation(
        self,
        conversation: Dict[str, Any],
        format_type: str = "standard"
    ) -> Dict[str, Any]:
        """
        Format a single conversation for training.

        Args:
            conversation: Conversation dict with messages.
            format_type: Output format (standard, alpaca, sharegpt).

        Returns:
            Formatted conversation dict.
        """
        if format_type == "standard":
            return self._format_standard(conversation)
        elif format_type == "alpaca":
            return self._format_alpaca(conversation)
        elif format_type == "sharegpt":
            return self._format_sharegpt(conversation)
        else:
            raise ValueError(f"Unknown format type: {format_type}")

    def _format_standard(self, conversation: Dict[str, Any]) -> Dict[str, Any]:
        """Format in standard instruction-tuning format."""
        messages = conversation.get("messages", [])

        # Extract quality score from metadata or calculate
        quality_score = conversation.get("metadata", {}).get("quality_score", 0.5)

        # Filter out low-quality conversations
        if quality_score < 0.7:
            return None

        return {
            "messages": messages,
            "score": quality_score,
            "persona_id": conversation.get("persona_id"),
            "conversation_id": conversation.get("id"),
        }

    def _format_alpaca(self, conversation: Dict[str, Any]) -> Dict[str, Any]:
        """Format in Alpaca-style format (instruction, input, output)."""
        messages = conversation.get("messages", [])

        # Find system, user, assistant messages
        system_msg = ""
        pairs = []

        for msg in messages:
            role = msg.get("role")
            content = msg.get("content", "")

            if role == "system":
                system_msg = content
            elif role == "user":
                pairs.append({"instruction": content, "input": "", "output": ""})
            elif role == "assistant" and pairs:
                pairs[-1]["output"] = content

        # Return first pair or None
        if not pairs:
            return None

        result = pairs[0].copy()
        if system_msg:
            result["system"] = system_msg

        result["score"] = conversation.get("metadata", {}).get("quality_score", 0.5)
        return result

    def _format_sharegpt(self, conversation: Dict[str, Any]) -> Dict[str, Any]:
        """Format in ShareGPT-style format (conversations array)."""
        messages = conversation.get("messages", [])

        # Convert to ShareGPT format
        convs = []
        for msg in messages:
            role = msg.get("role")
            if role == "system":
                role = "system"
            elif role == "user":
                role = "human"
            elif role == "assistant":
                role = "gpt"

            convs.append({
                "from": role,
                "value": msg.get("content", ""),
            })

        return {
            "id": conversation.get("id"),
            "conversations": convs,
            "score": conversation.get("metadata", {}).get("quality_score", 0.5),
            "persona_id": conversation.get("persona_id"),
        }

    def format_batch(
        self,
        conversations: List[Dict[str, Any]],
        format_type: str = "standard",
        min_score: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Format a batch of conversations.

        Args:
            conversations: List of conversation dicts.
            format_type: Output format type.
            min_score: Minimum quality score to include.

        Returns:
            List of formatted conversations.
        """
        formatted = []
        for conv in conversations:
            result = self.format_conversation(conv, format_type)
            if result and result.get("score", 0) >= min_score:
                formatted.append(result)

        return formatted

    def save_jsonl(
        self,
        conversations: List[Dict[str, Any]],
        filename: str,
        format_type: str = "standard"
    ) -> str:
        """
        Save conversations to a JSONL file.

        Args:
            conversations: List of conversation dicts.
            filename: Output filename (without extension).
            format_type: Output format type.

        Returns:
            Path to saved file.
        """
        formatted = self.format_batch(conversations, format_type)

        output_path = self.output_dir / f"{filename}.jsonl"

        with open(output_path, 'w', encoding='utf-8') as f:
            for conv in formatted:
                f.write(json.dumps(conv, ensure_ascii=False) + '\n')

        return str(output_path)

    def create_train_val_split(
        self,
        conversations: List[Dict[str, Any]],
        val_ratio: float = 0.1,
        shuffle: bool = True,
        seed: int = 42
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Split conversations into training and validation sets.

        Args:
            conversations: List of conversation dicts.
            val_ratio: Fraction to use for validation.
            shuffle: Whether to shuffle before splitting.
            seed: Random seed for reproducibility.

        Returns:
            Tuple of (train_conversations, val_conversations).
        """
        import random

        rng = random.Random(seed)
        data = conversations.copy()

        if shuffle:
            rng.shuffle(data)

        split_idx = int(len(data) * (1 - val_ratio))
        return data[:split_idx], data[split_idx:]

    def save_split_datasets(
        self,
        conversations: List[Dict[str, Any]],
        base_filename: str,
        val_ratio: float = 0.1,
        format_type: str = "standard"
    ) -> Dict[str, str]:
        """
        Create and save train/validation split.

        Args:
            conversations: List of conversation dicts.
            base_filename: Base name for output files.
            val_ratio: Validation set ratio.
            format_type: Output format type.

        Returns:
            Dict mapping split name to file path.
        """
        train_data, val_data = self.create_train_val_split(conversations, val_ratio)

        paths = {}

        if train_data:
            train_path = self.save_jsonl(train_data, f"{base_filename}_train", format_type)
            paths["train"] = train_path

        if val_data:
            val_path = self.save_jsonl(val_data, f"{base_filename}_val", format_type)
            paths["validation"] = val_path

        return paths

    def load_jsonl(self, filepath: str) -> List[Dict[str, Any]]:
        """
        Load conversations from a JSONL file.

        Args:
            filepath: Path to JSONL file.

        Returns:
            List of conversation dicts.
        """
        conversations = []
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    conversations.append(json.loads(line))
        return conversations

    def get_statistics(self, conversations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate dataset statistics.

        Args:
            conversations: List of conversation dicts.

        Returns:
            Dict with statistics.
        """
        if not conversations:
            return {"count": 0}

        total_messages = 0
        total_tokens = 0
        scores = []

        for conv in conversations:
            messages = conv.get("messages", conv.get("conversations", []))
            total_messages += len(messages)

            for msg in messages:
                content = msg.get("content", msg.get("value", ""))
                total_tokens += len(content.split())  # Rough token estimate

            score = conv.get("score", 0.5)
            scores.append(score)

        return {
            "count": len(conversations),
            "total_messages": total_messages,
            "avg_messages_per_conv": total_messages / len(conversations),
            "estimated_tokens": total_tokens,
            "avg_quality_score": sum(scores) / len(scores),
            "min_quality_score": min(scores),
            "max_quality_score": max(scores),
        }


# Convenience functions
def format_for_training(
    conversations: List[Dict[str, Any]],
    output_dir: str = None,
    base_filename: str = "dataset",
    format_type: str = "standard"
) -> Dict[str, str]:
    """
    Format conversations and save as train/val split.

    Args:
        conversations: List of conversation dicts.
        output_dir: Output directory.
        base_filename: Base filename for outputs.
        format_type: Output format type.

    Returns:
        Dict mapping split names to file paths.
    """
    formatter = DatasetFormatter(output_dir)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{base_filename}_{timestamp}"
    return formatter.save_split_datasets(conversations, filename, format_type=format_type)

"""
Model Training Script for Commit Analyzer Agent

This script provides functionality to train and fine-tune AI models on
commit-stack trace relationships for better root cause analysis.
"""

import os
import json
import csv
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TrainingDataGenerator:
    """Generate training data from commit-stack trace pairs."""
    
    def __init__(self, data_dir: str = "training_data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
    
    def create_synthetic_data(self, num_samples: int = 1000) -> List[Dict]:
        """Create synthetic training data."""
        logger.info(f"Creating {num_samples} synthetic training samples...")
        
        training_data = []
        
        # Common error patterns and their likely causes
        error_patterns = [
            {
                "error_type": "KeyError",
                "error_message": "KeyError: 'count'",
                "likely_causes": [
                    "Remove count field from data structure",
                    "Change data access pattern",
                    "Add default value handling",
                    "Fix data validation"
                ],
                "keywords": ["count", "key", "dictionary", "data"]
            },
            {
                "error_type": "ZeroDivisionError",
                "error_message": "ZeroDivisionError: division by zero",
                "likely_causes": [
                    "Add zero check before division",
                    "Fix calculation logic",
                    "Add error handling",
                    "Validate input data"
                ],
                "keywords": ["division", "zero", "calculation", "math"]
            },
            {
                "error_type": "AttributeError",
                "error_message": "AttributeError: 'NoneType' object has no attribute 'method'",
                "likely_causes": [
                    "Add null check before method call",
                    "Fix object initialization",
                    "Add error handling",
                    "Validate object state"
                ],
                "keywords": ["null", "none", "attribute", "method"]
            },
            {
                "error_type": "IndexError",
                "error_message": "IndexError: list index out of range",
                "likely_causes": [
                    "Add bounds checking",
                    "Fix array access logic",
                    "Add error handling",
                    "Validate array length"
                ],
                "keywords": ["index", "array", "list", "bounds"]
            },
            {
                "error_type": "TypeError",
                "error_message": "TypeError: unsupported operand type(s) for +: 'int' and 'str'",
                "likely_causes": [
                    "Fix type conversion",
                    "Add type checking",
                    "Fix data type handling",
                    "Add validation"
                ],
                "keywords": ["type", "conversion", "string", "integer"]
            }
        ]
        
        # Generate synthetic samples
        for i in range(num_samples):
            pattern = error_patterns[i % len(error_patterns)]
            
            # Create synthetic commit
            commit = self._create_synthetic_commit(pattern, i)
            
            # Create synthetic stack trace
            stack_trace = self._create_synthetic_stack_trace(pattern, i)
            
            # Determine if this commit is likely to cause the error
            is_causal = self._determine_causality(commit, pattern)
            
            training_sample = {
                "id": f"sample_{i:04d}",
                "stack_trace": stack_trace,
                "commit": commit,
                "is_causal": is_causal,
                "confidence_score": self._calculate_confidence(commit, pattern, is_causal),
                "reasoning": self._generate_reasoning(commit, pattern, is_causal),
                "metadata": {
                    "error_type": pattern["error_type"],
                    "generated_at": datetime.now().isoformat(),
                    "sample_type": "synthetic"
                }
            }
            
            training_data.append(training_sample)
        
        logger.info(f"Generated {len(training_data)} training samples")
        return training_data
    
    def _create_synthetic_commit(self, pattern: Dict, sample_id: int) -> Dict:
        """Create a synthetic commit based on error pattern."""
        keywords = pattern["keywords"]
        keyword = keywords[sample_id % len(keywords)]
        
        commit_messages = [
            f"Fix {keyword} handling in data processing",
            f"Add {keyword} validation to prevent errors",
            f"Update {keyword} logic to handle edge cases",
            f"Improve {keyword} error handling",
            f"Refactor {keyword} implementation",
            f"Add {keyword} safety checks",
            f"Fix {keyword} related bug",
            f"Update {keyword} configuration"
        ]
        
        return {
            "sha": f"abc{sample_id:04d}def",
            "message": commit_messages[sample_id % len(commit_messages)],
            "author": f"developer_{sample_id % 5}",
            "date": datetime.now().isoformat(),
            "files_changed": [
                f"src/utils.py",
                f"tests/test_utils.py",
                f"config/settings.py"
            ],
            "additions": 10 + (sample_id % 20),
            "deletions": 5 + (sample_id % 10),
            "diff": f"diff --git a/src/utils.py b/src/utils.py\nindex {sample_id}..{sample_id+1} 100644\n--- a/src/utils.py\n+++ b/src/utils.py\n@@ -{sample_id},6 +{sample_id},6 @@\n-    return data['value']\n+    return data.get('value', 0)\n"
        }
    
    def _create_synthetic_stack_trace(self, pattern: Dict, sample_id: int) -> str:
        """Create a synthetic stack trace based on error pattern."""
        error_type = pattern["error_type"]
        error_message = pattern["error_message"]
        
        stack_traces = {
            "KeyError": f"""Traceback (most recent call last):
  File "app.py", line {25 + sample_id % 10}, in <module>
    result = process_data(data)
  File "utils.py", line {42 + sample_id % 10}, in process_data
    return data['value'] / data['count']
{error_message}""",
            
            "ZeroDivisionError": f"""Traceback (most recent call last):
  File "app.py", line {25 + sample_id % 10}, in <module>
    result = calculate_average(values)
  File "utils.py", line {42 + sample_id % 10}, in calculate_average
    return sum(values) / len(values)
{error_message}""",
            
            "AttributeError": f"""Traceback (most recent call last):
  File "app.py", line {25 + sample_id % 10}, in <module>
    result = obj.process()
  File "utils.py", line {42 + sample_id % 10}, in process
    return obj.method()
{error_message}""",
            
            "IndexError": f"""Traceback (most recent call last):
  File "app.py", line {25 + sample_id % 10}, in <module>
    result = get_item(items, index)
  File "utils.py", line {42 + sample_id % 10}, in get_item
    return items[index]
{error_message}""",
            
            "TypeError": f"""Traceback (most recent call last):
  File "app.py", line {25 + sample_id % 10}, in <module>
    result = combine_data(value1, value2)
  File "utils.py", line {42 + sample_id % 10}, in combine_data
    return value1 + value2
{error_message}"""
        }
        
        return stack_traces.get(error_type, f"{error_type}: {error_message}")
    
    def _determine_causality(self, commit: Dict, pattern: Dict) -> bool:
        """Determine if commit is likely to cause the error."""
        # Simple heuristic: if commit message contains relevant keywords
        message_lower = commit["message"].lower()
        keywords = [k.lower() for k in pattern["keywords"]]
        
        # 70% chance of being causal if keywords match
        keyword_match = any(keyword in message_lower for keyword in keywords)
        return keyword_match and (hash(commit["sha"]) % 10 < 7)
    
    def _calculate_confidence(self, commit: Dict, pattern: Dict, is_causal: bool) -> float:
        """Calculate confidence score for the relationship."""
        base_confidence = 0.3 if is_causal else 0.1
        
        # Boost confidence based on keyword matches
        message_lower = commit["message"].lower()
        keywords = [k.lower() for k in pattern["keywords"]]
        keyword_matches = sum(1 for keyword in keywords if keyword in message_lower)
        
        keyword_boost = min(keyword_matches * 0.2, 0.4)
        
        # Add some randomness
        random_factor = (hash(commit["sha"]) % 100) / 100 * 0.2
        
        return min(base_confidence + keyword_boost + random_factor, 1.0)
    
    def _generate_reasoning(self, commit: Dict, pattern: Dict, is_causal: bool) -> str:
        """Generate reasoning for the relationship."""
        if is_causal:
            return f"The commit modifies code related to {pattern['error_type']} handling, which could introduce the error."
        else:
            return f"The commit doesn't appear to be directly related to {pattern['error_type']} handling."
    
    def save_training_data(self, data: List[Dict], filename: str = "training_data.json"):
        """Save training data to file."""
        filepath = self.data_dir / filename
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
        
        logger.info(f"Training data saved to {filepath}")
        return filepath
    
    def load_training_data(self, filename: str = "training_data.json") -> List[Dict]:
        """Load training data from file."""
        filepath = self.data_dir / filename
        
        if not filepath.exists():
            logger.warning(f"Training data file {filepath} not found")
            return []
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        logger.info(f"Loaded {len(data)} training samples from {filepath}")
        return data


class ModelTrainer:
    """Train and fine-tune AI models for commit analysis."""
    
    def __init__(self, model_type: str = "gemini"):
        self.model_type = model_type
        self.training_history = []
    
    def prepare_training_data(self, data: List[Dict]) -> Tuple[List[str], List[float]]:
        """Prepare training data for model fine-tuning."""
        prompts = []
        targets = []
        
        for sample in data:
            # Create training prompt
            prompt = self._create_training_prompt(sample)
            prompts.append(prompt)
            
            # Target is the confidence score
            targets.append(sample["confidence_score"])
        
        return prompts, targets
    
    def _create_training_prompt(self, sample: Dict) -> str:
        """Create training prompt from sample."""
        stack_trace = sample["stack_trace"]
        commit = sample["commit"]
        
        prompt = f"""Analyze the relationship between this stack trace and commit:

STACK TRACE:
{stack_trace}

COMMIT:
- SHA: {commit['sha']}
- Message: {commit['message']}
- Author: {commit['author']}
- Files Changed: {', '.join(commit['files_changed'])}
- Additions: {commit['additions']}
- Deletions: {commit['deletions']}
- Diff: {commit['diff']}

Provide a confidence score (0.0 to 1.0) for whether this commit likely caused the error.

Confidence Score: {sample['confidence_score']}
Reasoning: {sample['reasoning']}"""
        
        return prompt
    
    def train_model(self, training_data: List[Dict], epochs: int = 10) -> Dict:
        """Train the model on the provided data."""
        logger.info(f"Starting model training with {len(training_data)} samples")
        
        # Prepare data
        prompts, targets = self.prepare_training_data(training_data)
        
        # Split into train/validation
        split_idx = int(len(prompts) * 0.8)
        train_prompts, val_prompts = prompts[:split_idx], prompts[split_idx:]
        train_targets, val_targets = targets[:split_idx], targets[split_idx:]
        
        # Training loop (simplified - in practice, you'd use actual model fine-tuning)
        training_history = {
            "epochs": [],
            "train_loss": [],
            "val_loss": [],
            "train_accuracy": [],
            "val_accuracy": []
        }
        
        for epoch in range(epochs):
            # Simulate training (replace with actual model training)
            train_loss = self._simulate_training_epoch(train_prompts, train_targets)
            val_loss = self._simulate_validation(val_prompts, val_targets)
            
            train_acc = self._calculate_accuracy(train_prompts, train_targets)
            val_acc = self._calculate_accuracy(val_prompts, val_targets)
            
            training_history["epochs"].append(epoch + 1)
            training_history["train_loss"].append(train_loss)
            training_history["val_loss"].append(val_loss)
            training_history["train_accuracy"].append(train_acc)
            training_history["val_accuracy"].append(val_acc)
            
            logger.info(f"Epoch {epoch + 1}/{epochs} - Train Loss: {train_loss:.4f}, Val Loss: {val_loss:.4f}")
        
        self.training_history = training_history
        return training_history
    
    def _simulate_training_epoch(self, prompts: List[str], targets: List[float]) -> float:
        """Simulate training epoch (replace with actual training)."""
        # This is a placeholder - replace with actual model training
        return np.random.uniform(0.1, 0.3)
    
    def _simulate_validation(self, prompts: List[str], targets: List[float]) -> float:
        """Simulate validation (replace with actual validation)."""
        # This is a placeholder - replace with actual validation
        return np.random.uniform(0.15, 0.35)
    
    def _calculate_accuracy(self, prompts: List[str], targets: List[float]) -> float:
        """Calculate accuracy (placeholder)."""
        # This is a placeholder - replace with actual accuracy calculation
        return np.random.uniform(0.7, 0.9)
    
    def save_model(self, model_path: str = "trained_model"):
        """Save the trained model."""
        # This is a placeholder - replace with actual model saving
        model_dir = Path(model_path)
        model_dir.mkdir(exist_ok=True)
        
        # Save training history
        history_file = model_dir / "training_history.json"
        with open(history_file, 'w') as f:
            json.dump(self.training_history, f, indent=2)
        
        # Save model metadata
        metadata = {
            "model_type": self.model_type,
            "trained_at": datetime.now().isoformat(),
            "training_samples": len(self.training_history.get("epochs", [])),
            "final_train_loss": self.training_history.get("train_loss", [0])[-1],
            "final_val_loss": self.training_history.get("val_loss", [0])[-1]
        }
        
        metadata_file = model_dir / "metadata.json"
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"Model saved to {model_path}")
        return model_path
    
    def evaluate_model(self, test_data: List[Dict]) -> Dict:
        """Evaluate the trained model on test data."""
        logger.info(f"Evaluating model on {len(test_data)} test samples")
        
        predictions = []
        actuals = []
        
        for sample in test_data:
            # Simulate prediction (replace with actual model prediction)
            prediction = self._predict(sample)
            predictions.append(prediction)
            actuals.append(sample["confidence_score"])
        
        # Calculate metrics
        mse = np.mean((np.array(predictions) - np.array(actuals)) ** 2)
        mae = np.mean(np.abs(np.array(predictions) - np.array(actuals)))
        
        # Calculate accuracy within tolerance
        tolerance = 0.1
        accuracy = np.mean(np.abs(np.array(predictions) - np.array(actuals)) < tolerance)
        
        metrics = {
            "mse": mse,
            "mae": mae,
            "accuracy_within_tolerance": accuracy,
            "tolerance": tolerance,
            "num_samples": len(test_data)
        }
        
        logger.info(f"Evaluation metrics: MSE={mse:.4f}, MAE={mae:.4f}, Accuracy={accuracy:.2%}")
        return metrics
    
    def _predict(self, sample: Dict) -> float:
        """Make prediction for a sample (placeholder)."""
        # This is a placeholder - replace with actual model prediction
        return np.random.uniform(0.0, 1.0)


def main():
    """Main training function."""
    logger.info("🚀 Starting Commit Analyzer Agent Model Training")
    
    # Initialize components
    data_generator = TrainingDataGenerator()
    trainer = ModelTrainer(model_type="gemini")
    
    # Generate training data
    training_data = data_generator.create_synthetic_data(num_samples=1000)
    
    # Save training data
    data_generator.save_training_data(training_data)
    
    # Split data into train/test
    split_idx = int(len(training_data) * 0.8)
    train_data = training_data[:split_idx]
    test_data = training_data[split_idx:]
    
    # Train model
    training_history = trainer.train_model(train_data, epochs=10)
    
    # Save model
    model_path = trainer.save_model()
    
    # Evaluate model
    evaluation_metrics = trainer.evaluate_model(test_data)
    
    # Save evaluation results
    eval_file = Path("training_results.json")
    results = {
        "training_history": training_history,
        "evaluation_metrics": evaluation_metrics,
        "model_path": model_path,
        "training_samples": len(train_data),
        "test_samples": len(test_data),
        "completed_at": datetime.now().isoformat()
    }
    
    with open(eval_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    logger.info(f"✅ Training completed! Results saved to {eval_file}")
    logger.info(f"📊 Final metrics: MSE={evaluation_metrics['mse']:.4f}, Accuracy={evaluation_metrics['accuracy_within_tolerance']:.2%}")


if __name__ == "__main__":
    main() 
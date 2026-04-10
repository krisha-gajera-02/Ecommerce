"""
Inference utilities for clothing CLIP model.

Provides:
1. Search by image: find similar products given an uploaded image
2. Search by text: find products matching a text query
3. Embedding extraction for building search indices
"""

import os
from typing import List, Tuple
from pathlib import Path

import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image
import torchvision.transforms as T

from app.clip_model.model import ClothingCLIP
from app.clip_model.dataset import SimpleTokenizer


class ClothingCLIPInference:
    """
    Wrapper for inference with trained CLIP model.
    Handles model loading, preprocessing, and similarity search.
    """

    def __init__(self, checkpoint_path: str, device: str = "cpu"):
        self.device = torch.device(device)

        # Load checkpoint
        print(f"Loading model from {checkpoint_path}...")
        checkpoint = torch.load(checkpoint_path, map_location=self.device, weights_only=False)

        # Restore tokenizer
        self.tokenizer = SimpleTokenizer()
        self.tokenizer.word2idx = checkpoint["tokenizer_word2idx"]
        self.tokenizer.idx2word = checkpoint["tokenizer_idx2word"]

        # Restore model
        args = checkpoint["args"]
        self.model = ClothingCLIP(
            vocab_size=len(self.tokenizer.word2idx),
            embed_dim=args["embed_dim"]
        ).to(self.device)
        self.model.load_state_dict(checkpoint["model_state"])
        self.model.eval()

        # Image preprocessing (no augmentation for inference)
        self.image_transform = T.Compose([
            T.Resize((128, 128)),
            T.ToTensor(),
            T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
        ])

        print("✓ Model loaded successfully")

    @torch.no_grad()
    def encode_image(self, image: Image.Image) -> np.ndarray:
        """
        Encode a PIL image to embedding vector.
        Returns: (embed_dim,) numpy array, L2-normalized
        """
        img_tensor = self.image_transform(image).unsqueeze(0).to(self.device)
        embedding = self.model.encode_image(img_tensor)
        return embedding.cpu().numpy()[0]

    @torch.no_grad()
    def encode_image_from_path(self, image_path: str) -> np.ndarray:
        """Encode image from file path."""
        img = Image.open(image_path).convert("RGB")
        return self.encode_image(img)

    @torch.no_grad()
    def encode_image_from_bytes(self, image_bytes: bytes) -> np.ndarray:
        """Encode image from bytes (e.g., uploaded file)."""
        import io
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        return self.encode_image(img)

    @torch.no_grad()
    def encode_text(self, text: str) -> np.ndarray:
        """
        Encode text query to embedding vector.
        Returns: (embed_dim,) numpy array, L2-normalized
        """
        tokens = torch.tensor(
            [self.tokenizer.encode(text, max_len=32)],
            dtype=torch.long
        ).to(self.device)
        embedding = self.model.encode_text(tokens)
        return embedding.cpu().numpy()[0]

    def search_by_image(
        self,
        query_image: Image.Image,
        product_embeddings: np.ndarray,
        product_ids: List[str],
        top_k: int = 20
    ) -> List[Tuple[str, float]]:
        """
        Find similar products given a query image.

        Args:
            query_image: PIL Image
            product_embeddings: (N, embed_dim) array of product embeddings
            product_ids: list of product IDs corresponding to embeddings
            top_k: number of results to return

        Returns:
            List of (product_id, similarity_score) tuples, sorted by score
        """
        query_emb = self.encode_image(query_image)
        similarities = product_embeddings @ query_emb  # cosine similarity
        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = [
            (product_ids[i], float(similarities[i]))
            for i in top_indices
        ]
        return results

    def search_by_text(
        self,
        query_text: str,
        product_embeddings: np.ndarray,
        product_ids: List[str],
        top_k: int = 20
    ) -> List[Tuple[str, float]]:
        """
        Find products matching a text query.

        Args:
            query_text: search query (e.g., "blue denim jeans")
            product_embeddings: (N, embed_dim) array of product embeddings
            product_ids: list of product IDs
            top_k: number of results

        Returns:
            List of (product_id, similarity_score) tuples
        """
        query_emb = self.encode_text(query_text)
        similarities = product_embeddings @ query_emb
        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = [
            (product_ids[i], float(similarities[i]))
            for i in top_indices
        ]
        return results

    def batch_encode_images(self, image_paths: List[str], batch_size: int = 32) -> np.ndarray:
        """
        Encode multiple images efficiently in batches.
        Useful for building product embedding index.

        Returns: (N, embed_dim) array
        """
        embeddings = []

        for i in range(0, len(image_paths), batch_size):
            batch_paths = image_paths[i:i + batch_size]
            batch_tensors = []

            for path in batch_paths:
                try:
                    img = Image.open(path).convert("RGB")
                    tensor = self.image_transform(img)
                    batch_tensors.append(tensor)
                except Exception as e:
                    print(f"Error loading {path}: {e}")
                    continue

            if not batch_tensors:
                continue

            batch = torch.stack(batch_tensors).to(self.device)
            with torch.no_grad():
                batch_emb = self.model.encode_image(batch)
            embeddings.append(batch_emb.cpu().numpy())

            if (i // batch_size) % 10 == 0:
                print(f"Encoded {i + len(batch_tensors)}/{len(image_paths)} images")

        if not embeddings:
            return np.zeros((0, 256), dtype=np.float32)
        return np.vstack(embeddings)


# ── Standalone functions for integration ─────────────────────────────────────

_inference_model: ClothingCLIPInference = None


def get_inference_model(checkpoint_path: str = None) -> ClothingCLIPInference:
    """
    Lazy-load inference model (singleton pattern).
    Default checkpoint: backend/app/clip_model/checkpoints/best_model.pt
    """
    global _inference_model
    if _inference_model is None:
        if checkpoint_path is None:
            checkpoint_path = os.path.join(
                Path(__file__).parent, "checkpoints", "best_model.pt"
            )
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _inference_model = ClothingCLIPInference(checkpoint_path, device)
    return _inference_model


def embed_image_bytes(image_bytes: bytes) -> np.ndarray:
    """Convenience function: encode image from bytes."""
    model = get_inference_model()
    return model.encode_image_from_bytes(image_bytes)


def embed_text(text: str) -> np.ndarray:
    """Convenience function: encode text query."""
    model = get_inference_model()
    return model.encode_text(text)


def search_image(
    image_bytes: bytes,
    product_embeddings: np.ndarray,
    product_ids: List[str],
    top_k: int = 20
) -> List[Tuple[str, float]]:
    """Convenience function: search by image."""
    import io
    model = get_inference_model()
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    return model.search_by_image(img, product_embeddings, product_ids, top_k)


def search_text(
    query: str,
    product_embeddings: np.ndarray,
    product_ids: List[str],
    top_k: int = 20
) -> List[Tuple[str, float]]:
    """Convenience function: search by text."""
    model = get_inference_model()
    return model.search_by_text(query, product_embeddings, product_ids, top_k)

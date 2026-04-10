"""
Dataset and tokenizer for clothing CLIP training.

Design choices:
- Simple word-level tokenizer: clothing descriptions are short and domain-specific.
  No need for BPE/WordPiece complexity.
- Augmentations: random crop, flip, color jitter. Helps model generalise to
  different lighting/angles. Crucial for small datasets.
- Fixed image size 128×128: smaller than 224 to speed up training; still enough
  resolution for clothing patterns.
"""

import os
import re
from typing import List, Tuple
from collections import Counter

import torch
from torch.utils.data import Dataset
from PIL import Image
import torchvision.transforms as T
import pandas as pd


# ── Tokenizer ─────────────────────────────────────────────────────────────────

class SimpleTokenizer:
    """
    Word-level tokenizer with special tokens.
    Builds vocab from training texts, handles OOV with <UNK>.
    """

    def __init__(self, vocab_size: int = 5000):
        self.vocab_size = vocab_size
        self.word2idx = {"<PAD>": 0, "<UNK>": 1}
        self.idx2word = {0: "<PAD>", 1: "<UNK>"}

    def build_vocab(self, texts: List[str]):
        """Build vocab from list of texts."""
        words = []
        for text in texts:
            words.extend(self._tokenize_text(text))

        # Count and keep top vocab_size-2 (reserve PAD, UNK)
        counter = Counter(words)
        most_common = counter.most_common(self.vocab_size - 2)

        for idx, (word, _) in enumerate(most_common, start=2):
            self.word2idx[word] = idx
            self.idx2word[idx] = word

        print(f"Built vocab: {len(self.word2idx)} tokens")

    def _tokenize_text(self, text: str) -> List[str]:
        """Lowercase, remove punctuation, split."""
        text = text.lower()
        text = re.sub(r"[^\w\s]", "", text)
        return text.split()

    def encode(self, text: str, max_len: int = 32) -> List[int]:
        """Convert text to token ids, pad/truncate to max_len."""
        tokens = self._tokenize_text(text)
        ids = [self.word2idx.get(w, 1) for w in tokens]  # 1 = <UNK>
        # Pad or truncate
        if len(ids) < max_len:
            ids += [0] * (max_len - len(ids))
        else:
            ids = ids[:max_len]
        return ids

    def decode(self, ids: List[int]) -> str:
        """Convert token ids back to text."""
        words = [self.idx2word.get(i, "<UNK>") for i in ids if i != 0]
        return " ".join(words)


# ── Dataset ───────────────────────────────────────────────────────────────────

class ClothingDataset(Dataset):
    """
    Loads images + text from styles.csv.
    Text = concatenation of: gender, subCategory, articleType, baseColour, usage.
    This gives rich semantic info for matching.
    """

    def __init__(
        self,
        csv_path: str,
        images_dir: str,
        tokenizer: SimpleTokenizer,
        max_text_len: int = 32,
        image_size: int = 128,
        augment: bool = True,
    ):
        self.images_dir = images_dir
        self.tokenizer = tokenizer
        self.max_text_len = max_text_len

        # Load CSV
        df = pd.read_csv(csv_path, on_bad_lines="skip")
        df = df.dropna(subset=["id"])

        # Build text descriptions
        text_cols = ["gender", "subCategory", "articleType", "baseColour", "usage"]
        df["text"] = df[text_cols].fillna("").agg(" ".join, axis=1)

        # Keep only rows with existing images
        df["img_path"] = df["id"].astype(str).apply(
            lambda x: os.path.join(images_dir, f"{x}.jpg")
        )
        df = df[df["img_path"].apply(os.path.exists)]

        self.data = df[["img_path", "text"]].values.tolist()
        print(f"Loaded {len(self.data)} image-text pairs")

        # Image transforms
        if augment:
            self.transform = T.Compose([
                T.Resize((image_size + 16, image_size + 16)),
                T.RandomCrop(image_size),
                T.RandomHorizontalFlip(p=0.5),
                T.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.1),
                T.ToTensor(),
                T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ])
        else:
            self.transform = T.Compose([
                T.Resize((image_size, image_size)),
                T.ToTensor(),
                T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ])

    def __len__(self) -> int:
        return len(self.data)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        img_path, text = self.data[idx]

        # Load image
        img = Image.open(img_path).convert("RGB")
        img = self.transform(img)

        # Tokenize text
        tokens = torch.tensor(
            self.tokenizer.encode(text, self.max_text_len),
            dtype=torch.long
        )

        return img, tokens

"""
Train a binary clothing detector using MobileNetV2 as feature extractor.

Dataset:
  - Clothing (label=1): images whose ID exists in styles.csv  (~15,840)
  - Non-clothing (label=0): images whose ID is NOT in styles.csv (~27,524)

We freeze MobileNetV2 and train only a small classifier head.
This takes ~5-10 minutes on CPU for 5 epochs.

Usage:
    python app/clip_model/train_detector.py
"""

import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, random_split
import torchvision.models as models
import torchvision.transforms as T
from PIL import Image
import pandas as pd
import numpy as np
from tqdm import tqdm

IMAGES_DIR  = Path(__file__).parent.parent.parent / "model_images"
CSV_PATH    = Path(__file__).parent.parent.parent / "styles.csv"
OUT_PATH    = Path(__file__).parent / "checkpoints" / "detector.pt"

BATCH_SIZE  = 32
EPOCHS      = 5
LR          = 1e-3
VAL_SPLIT   = 0.1
MAX_NON_CLOTHING = 20000   # cap to avoid huge imbalance
NUM_WORKERS = 0            # 0 = main process only, faster on Windows CPU


# ── Dataset ───────────────────────────────────────────────────────────────────

class ClothingDetectorDataset(Dataset):
    def __init__(self, samples, transform):
        self.samples = samples   # list of (path, label)
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        path, label = self.samples[idx]
        img = Image.open(path).convert("RGB")
        return self.transform(img), torch.tensor(label, dtype=torch.float32)


def build_samples():
    df = pd.read_csv(CSV_PATH, on_bad_lines="skip")
    clothing_ids = set(df["id"].astype(str).tolist())

    all_files = [f for f in os.listdir(IMAGES_DIR) if f.endswith(".jpg")]

    clothing, non_clothing = [], []
    for f in all_files:
        fid = f.replace(".jpg", "")
        path = str(IMAGES_DIR / f)
        if fid in clothing_ids:
            clothing.append((path, 1))
        else:
            non_clothing.append((path, 0))

    # Cap non-clothing to avoid extreme imbalance
    import random
    random.shuffle(non_clothing)
    non_clothing = non_clothing[:MAX_NON_CLOTHING]

    print(f"Clothing samples:     {len(clothing)}")
    print(f"Non-clothing samples: {len(non_clothing)}")

    return clothing + non_clothing


# ── Model ─────────────────────────────────────────────────────────────────────

def build_model():
    """
    MobileNetV2 backbone (frozen) + small trainable classifier head.
    Freezing the backbone means we only train ~1k parameters — very fast.
    """
    backbone = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.DEFAULT)
    # Freeze all backbone weights
    for p in backbone.parameters():
        p.requires_grad = False

    # Replace classifier head: 1280 → 256 → 1
    backbone.classifier = nn.Sequential(
        nn.Dropout(0.3),
        nn.Linear(1280, 256),
        nn.ReLU(),
        nn.Linear(256, 1),   # binary output
    )
    return backbone


# ── Training ──────────────────────────────────────────────────────────────────

def train():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")

    transform_train = T.Compose([
        T.Resize((64, 64)),
        T.RandomHorizontalFlip(),
        T.ColorJitter(brightness=0.2, contrast=0.2),
        T.ToTensor(),
        T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])
    transform_val = T.Compose([
        T.Resize((64, 64)),
        T.ToTensor(),
        T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    print("\nBuilding dataset...")
    samples = build_samples()

    val_size   = int(len(samples) * VAL_SPLIT)
    train_size = len(samples) - val_size

    # Split indices
    indices = list(range(len(samples)))
    import random; random.shuffle(indices)
    train_idx, val_idx = indices[:train_size], indices[train_size:]

    train_ds = ClothingDetectorDataset([samples[i] for i in train_idx], transform_train)
    val_ds   = ClothingDetectorDataset([samples[i] for i in val_idx],   transform_val)

    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, shuffle=True,  num_workers=NUM_WORKERS, pin_memory=False)
    val_loader   = DataLoader(val_ds,   batch_size=BATCH_SIZE, shuffle=False, num_workers=NUM_WORKERS, pin_memory=False)

    print(f"Train: {len(train_ds)} | Val: {len(val_ds)}")

    model     = build_model().to(device)
    criterion = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.Adam(model.classifier.parameters(), lr=LR)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)

    best_val_acc = 0.0

    for epoch in range(1, EPOCHS + 1):
        # Train
        model.train()
        total_loss, correct, total = 0.0, 0, 0
        for imgs, labels in tqdm(train_loader, desc=f"Epoch {epoch} train"):
            imgs, labels = imgs.to(device), labels.to(device)
            optimizer.zero_grad()
            logits = model(imgs).squeeze(1)
            loss   = criterion(logits, labels)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
            preds   = (torch.sigmoid(logits) >= 0.5).float()
            correct += (preds == labels).sum().item()
            total   += labels.size(0)

        train_acc = correct / total

        # Validate
        model.eval()
        val_correct, val_total = 0, 0
        with torch.no_grad():
            for imgs, labels in tqdm(val_loader, desc=f"Epoch {epoch} val"):
                imgs, labels = imgs.to(device), labels.to(device)
                logits = model(imgs).squeeze(1)
                preds  = (torch.sigmoid(logits) >= 0.5).float()
                val_correct += (preds == labels).sum().item()
                val_total   += labels.size(0)

        val_acc = val_correct / val_total
        scheduler.step()

        print(f"Epoch {epoch}/{EPOCHS} | loss={total_loss/len(train_loader):.4f} | train_acc={train_acc:.4f} | val_acc={val_acc:.4f}")

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
            torch.save(model.state_dict(), OUT_PATH)
            print(f"  ✓ Saved best model (val_acc={val_acc:.4f})")

    print(f"\nTraining complete. Best val_acc={best_val_acc:.4f}")
    print(f"Model saved to {OUT_PATH}")


if __name__ == "__main__":
    train()

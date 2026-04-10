"""
Training script for clothing CLIP model.

Design choices:
- AdamW optimizer: weight decay helps prevent overfitting on small datasets.
- Cosine annealing LR: smooth decay from initial LR to near-zero. Standard for
  vision models; avoids sharp drops that can destabilise training.
- Gradient clipping: prevents exploding gradients, especially important when
  training text encoder from scratch.
- Batch size 64: good balance for contrastive learning (more negatives per batch)
  while fitting in typical GPU memory.
"""

import os
import sys
import argparse
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, random_split
from tqdm import tqdm

# Add parent dir to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.clip_model.model import ClothingCLIP
from app.clip_model.dataset import ClothingDataset, SimpleTokenizer
from app.clip_model.loss import CLIPLoss, compute_accuracy


def train_epoch(model, loader, criterion, optimizer, device, epoch):
    model.train()
    total_loss = 0.0
    total_acc = 0.0

    pbar = tqdm(loader, desc=f"Epoch {epoch}")
    for images, tokens in pbar:
        images = images.to(device)
        tokens = tokens.to(device)

        optimizer.zero_grad()

        # Forward
        logits, _, _ = model(images, tokens)
        loss = criterion(logits)

        # Backward
        loss.backward()
        # Clip gradients to prevent explosion
        nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()

        # Metrics
        acc = compute_accuracy(logits)
        total_loss += loss.item()
        total_acc += acc

        pbar.set_postfix({"loss": f"{loss.item():.4f}", "acc": f"{acc:.4f}"})

    avg_loss = total_loss / len(loader)
    avg_acc = total_acc / len(loader)
    return avg_loss, avg_acc


@torch.no_grad()
def validate(model, loader, criterion, device):
    model.eval()
    total_loss = 0.0
    total_acc = 0.0

    for images, tokens in tqdm(loader, desc="Validation"):
        images = images.to(device)
        tokens = tokens.to(device)

        logits, _, _ = model(images, tokens)
        loss = criterion(logits)
        acc = compute_accuracy(logits)

        total_loss += loss.item()
        total_acc += acc

    avg_loss = total_loss / len(loader)
    avg_acc = total_acc / len(loader)
    return avg_loss, avg_acc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=str, default="backend/styles.csv")
    parser.add_argument("--images", type=str, default="backend/model_images")
    parser.add_argument("--output", type=str, default="backend/app/clip_model/checkpoints")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch_size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--embed_dim", type=int, default=256)
    parser.add_argument("--vocab_size", type=int, default=5000)
    parser.add_argument("--val_split", type=float, default=0.1)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")

    # ── Build tokenizer ───────────────────────────────────────────────────────
    print("\n[1/5] Building tokenizer...")
    tokenizer = SimpleTokenizer(vocab_size=args.vocab_size)

    # Load all texts to build vocab
    import pandas as pd
    df = pd.read_csv(args.csv, on_bad_lines="skip")
    text_cols = ["gender", "subCategory", "articleType", "baseColour", "usage"]
    texts = df[text_cols].fillna("").agg(" ".join, axis=1).tolist()
    tokenizer.build_vocab(texts)

    # ── Create datasets ───────────────────────────────────────────────────────
    print("\n[2/5] Loading dataset...")
    full_dataset = ClothingDataset(
        csv_path=args.csv,
        images_dir=args.images,
        tokenizer=tokenizer,
        augment=True,
    )

    # Train/val split
    val_size = int(len(full_dataset) * args.val_split)
    train_size = len(full_dataset) - val_size
    train_dataset, val_dataset = random_split(
        full_dataset, [train_size, val_size],
        generator=torch.Generator().manual_seed(42)
    )

    # Disable augmentation for validation
    val_dataset.dataset.transform = ClothingDataset(
        csv_path=args.csv,
        images_dir=args.images,
        tokenizer=tokenizer,
        augment=False,
    ).transform

    train_loader = DataLoader(
        train_dataset, batch_size=args.batch_size,
        shuffle=True, num_workers=4, pin_memory=True
    )
    val_loader = DataLoader(
        val_dataset, batch_size=args.batch_size,
        shuffle=False, num_workers=4, pin_memory=True
    )

    print(f"Train: {len(train_dataset)} | Val: {len(val_dataset)}")

    # ── Model, loss, optimizer ────────────────────────────────────────────────
    print("\n[3/5] Initializing model...")
    model = ClothingCLIP(
        vocab_size=len(tokenizer.word2idx),
        embed_dim=args.embed_dim
    ).to(device)

    # Count parameters
    total_params = sum(p.numel() for p in model.parameters())
    print(f"Total parameters: {total_params:,}")

    criterion = CLIPLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)

    # Cosine annealing: LR decays from lr to 0 over all epochs
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=args.epochs, eta_min=1e-6
    )

    # ── Training loop ─────────────────────────────────────────────────────────
    print("\n[4/5] Training...")
    os.makedirs(args.output, exist_ok=True)

    best_val_loss = float("inf")

    for epoch in range(1, args.epochs + 1):
        train_loss, train_acc = train_epoch(
            model, train_loader, criterion, optimizer, device, epoch
        )
        val_loss, val_acc = validate(model, val_loader, criterion, device)

        scheduler.step()

        print(
            f"\nEpoch {epoch}/{args.epochs} | "
            f"Train Loss: {train_loss:.4f} Acc: {train_acc:.4f} | "
            f"Val Loss: {val_loss:.4f} Acc: {val_acc:.4f} | "
            f"LR: {scheduler.get_last_lr()[0]:.6f}"
        )

        # Save best model
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            checkpoint = {
                "epoch": epoch,
                "model_state": model.state_dict(),
                "optimizer_state": optimizer.state_dict(),
                "val_loss": val_loss,
                "val_acc": val_acc,
                "tokenizer_word2idx": tokenizer.word2idx,
                "tokenizer_idx2word": tokenizer.idx2word,
                "args": vars(args),
            }
            torch.save(checkpoint, os.path.join(args.output, "best_model.pt"))
            print(f"✓ Saved best model (val_loss: {val_loss:.4f})")

    # ── Save final model ──────────────────────────────────────────────────────
    print("\n[5/5] Saving final model...")
    final_checkpoint = {
        "epoch": args.epochs,
        "model_state": model.state_dict(),
        "tokenizer_word2idx": tokenizer.word2idx,
        "tokenizer_idx2word": tokenizer.idx2word,
        "args": vars(args),
    }
    torch.save(final_checkpoint, os.path.join(args.output, "final_model.pt"))
    print(f"✓ Training complete! Models saved to {args.output}")


if __name__ == "__main__":
    main()

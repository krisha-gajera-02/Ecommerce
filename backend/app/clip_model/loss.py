"""
Contrastive loss for CLIP-style training.

Design choice:
- Symmetric cross-entropy: treats image→text and text→image matching equally.
  Standard in CLIP. Each sample in a batch is a positive pair; all others are
  negatives. With batch size 64, each sample has 1 positive + 63 negatives.
- InfoNCE formulation: maximises similarity of matched pairs while pushing
  apart unmatched pairs. Proven effective for metric learning.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class CLIPLoss(nn.Module):
    """
    Symmetric contrastive loss.

    Given a batch of (image, text) pairs:
    - Compute similarity matrix: logits[i,j] = img[i] · text[j] * temperature
    - Image→text loss: cross-entropy where target is diagonal (i→i)
    - Text→image loss: cross-entropy on transposed logits
    - Final loss: average of both directions
    """

    def __init__(self):
        super().__init__()

    def forward(self, logits: torch.Tensor) -> torch.Tensor:
        """
        Args:
            logits: (B, B) similarity matrix, already scaled by temperature

        Returns:
            scalar loss
        """
        batch_size = logits.size(0)
        # Targets: diagonal indices [0, 1, 2, ..., B-1]
        targets = torch.arange(batch_size, device=logits.device)

        # Image→text: each image should match its corresponding text
        loss_i2t = F.cross_entropy(logits, targets)

        # Text→image: transpose logits
        loss_t2i = F.cross_entropy(logits.T, targets)

        return (loss_i2t + loss_t2i) / 2


def compute_accuracy(logits: torch.Tensor) -> float:
    """
    Compute top-1 accuracy: how often the highest similarity is the correct pair.
    Useful for monitoring training progress.
    """
    batch_size = logits.size(0)
    targets = torch.arange(batch_size, device=logits.device)

    # Image→text accuracy
    preds_i2t = logits.argmax(dim=1)
    acc_i2t = (preds_i2t == targets).float().mean()

    # Text→image accuracy
    preds_t2i = logits.T.argmax(dim=1)
    acc_t2i = (preds_t2i == targets).float().mean()

    return ((acc_i2t + acc_t2i) / 2).item()

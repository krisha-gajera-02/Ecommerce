"""
Custom CLIP-style model for clothing image-text similarity.

Design choices:
- Custom CNN: 4 conv blocks with BatchNorm + MaxPool. Shallow enough for 15k
  samples to avoid overfitting, deep enough to capture color/texture/shape.
- GRU text encoder: lighter than LSTM, handles variable-length descriptions well.
  Embedding layer trained from scratch on clothing vocabulary.
- Shared embedding dim (256): small enough to train fast, large enough for
  meaningful cosine similarity separation.
- Projection heads: linear layers that map each encoder's output into the
  shared space — standard in CLIP-style architectures.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


# ── Building block ────────────────────────────────────────────────────────────

def conv_block(in_ch: int, out_ch: int) -> nn.Sequential:
    """Conv → BN → ReLU → MaxPool.
    BN stabilises training on small datasets; MaxPool halves spatial dims."""
    return nn.Sequential(
        nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1, bias=False),
        nn.BatchNorm2d(out_ch),
        nn.ReLU(inplace=True),
        nn.MaxPool2d(2),
    )


# ── Image encoder ─────────────────────────────────────────────────────────────

class ClothingImageEncoder(nn.Module):
    """
    4-block custom CNN.
    Input : (B, 3, 128, 128)
    Output: (B, embed_dim)  — L2-normalised

    Channel progression 3→32→64→128→256 keeps parameter count low (~1.5M)
    while still learning colour gradients (early layers) and shape/texture
    (deeper layers) — both critical for clothing retrieval.
    """

    def __init__(self, embed_dim: int = 256):
        super().__init__()
        self.features = nn.Sequential(
            conv_block(3,   32),   # 128→64
            conv_block(32,  64),   # 64→32
            conv_block(64,  128),  # 32→16
            conv_block(128, 256),  # 16→8
        )
        # Global average pooling collapses spatial dims → translation invariant
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.proj = nn.Sequential(
            nn.Flatten(),
            nn.Linear(256, embed_dim),
            nn.ReLU(inplace=True),
            nn.Linear(embed_dim, embed_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.features(x)
        x = self.pool(x)
        x = self.proj(x)
        return F.normalize(x, dim=-1)


# ── Text encoder ──────────────────────────────────────────────────────────────

class ClothingTextEncoder(nn.Module):
    """
    Embedding + GRU encoder.
    Input : (B, seq_len)  token ids
    Output: (B, embed_dim) — L2-normalised

    GRU chosen over LSTM: fewer parameters, similar performance on short
    clothing descriptions (avg ~8 tokens). Bidirectional GRU captures both
    forward (e.g. "blue denim") and backward context.
    """

    def __init__(self, vocab_size: int, embed_dim: int = 256,
                 hidden_dim: int = 256, num_layers: int = 2):
        super().__init__()
        # embed_dim=128 for token embeddings; GRU hidden is separate
        self.embedding = nn.Embedding(vocab_size, 128, padding_idx=0)
        self.gru = nn.GRU(
            input_size=128,
            hidden_size=hidden_dim // 2,   # //2 because bidirectional
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=0.2 if num_layers > 1 else 0.0,
        )
        self.proj = nn.Sequential(
            nn.Linear(hidden_dim, embed_dim),
            nn.ReLU(inplace=True),
            nn.Linear(embed_dim, embed_dim),
        )

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        x = self.embedding(tokens)          # (B, T, 128)
        _, h = self.gru(x)                  # h: (2*layers, B, hidden//2)
        # Concat last forward + last backward hidden states
        h = torch.cat([h[-2], h[-1]], dim=-1)  # (B, hidden_dim)
        x = self.proj(h)
        return F.normalize(x, dim=-1)


# ── Full CLIP-style model ─────────────────────────────────────────────────────

class ClothingCLIP(nn.Module):
    """
    Wraps both encoders and exposes a learnable temperature parameter.
    Temperature (log-scaled) is the standard CLIP trick: lets the model
    learn how sharply to separate matched vs unmatched pairs.
    """

    def __init__(self, vocab_size: int, embed_dim: int = 256):
        super().__init__()
        self.image_encoder = ClothingImageEncoder(embed_dim)
        self.text_encoder  = ClothingTextEncoder(vocab_size, embed_dim)
        # Learnable log-temperature, initialised to log(1/0.07) ≈ 2.66
        self.log_temp = nn.Parameter(torch.tensor(2.6593))

    @property
    def temperature(self) -> torch.Tensor:
        # Clamp to avoid numerical explosion
        return self.log_temp.exp().clamp(max=100.0)

    def encode_image(self, images: torch.Tensor) -> torch.Tensor:
        return self.image_encoder(images)

    def encode_text(self, tokens: torch.Tensor) -> torch.Tensor:
        return self.text_encoder(tokens)

    def forward(self, images: torch.Tensor, tokens: torch.Tensor):
        img_emb  = self.encode_image(images)   # (B, D)
        text_emb = self.encode_text(tokens)    # (B, D)
        # Scaled cosine similarity matrix
        logits = self.temperature * (img_emb @ text_emb.T)  # (B, B)
        return logits, img_emb, text_emb

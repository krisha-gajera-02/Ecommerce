# Custom CLIP Model for Clothing Search

A from-scratch implementation of a CLIP-style image-text similarity model optimized for clothing e-commerce.

## Architecture Overview

### Image Encoder (Custom CNN)
- **4 convolutional blocks**: 3→32→64→128→256 channels
- Each block: Conv3x3 → BatchNorm → ReLU → MaxPool
- Global average pooling + 2-layer projection head
- Output: 256-dim L2-normalized embedding
- **Parameters**: ~1.5M (lightweight for small datasets)

**Design rationale**: 
- Shallow enough to avoid overfitting on 15k samples
- Deep enough to capture color gradients (early layers) and texture/shape (deeper layers)
- BatchNorm stabilizes training on small datasets

### Text Encoder (GRU-based)
- Word embedding layer (128-dim)
- 2-layer bidirectional GRU (256 hidden units)
- 2-layer projection head
- Output: 256-dim L2-normalized embedding
- **Parameters**: ~500k

**Design rationale**:
- GRU over LSTM: fewer parameters, similar performance on short texts
- Bidirectional: captures context from both directions ("blue denim" vs "denim blue")
- Trained from scratch on clothing vocabulary (no pretrained word embeddings needed)

### Loss Function
- **Symmetric contrastive loss** (InfoNCE)
- Image→text + text→image cross-entropy
- Learnable temperature parameter (CLIP-style)
- With batch size 64: 1 positive pair + 63 negative pairs per sample

## Training

### Prerequisites
```bash
pip install torch torchvision pandas pillow tqdm numpy
```

### Step 1: Train the model
```bash
python app/clip_model/train.py \
    --csv backend/styles.csv \
    --images backend/model_images \
    --output backend/app/clip_model/checkpoints \
    --epochs 30 \
    --batch_size 64 \
    --lr 1e-3 \
    --embed_dim 256 \
    --vocab_size 5000
```

**Training details**:
- **Optimizer**: AdamW (lr=1e-3, weight_decay=0.01)
- **Scheduler**: Cosine annealing (smooth decay to 1e-6)
- **Augmentation**: Random crop, horizontal flip, color jitter
- **Gradient clipping**: max_norm=1.0
- **Train/val split**: 90/10
- **Expected time**: ~2-3 hours on GPU for 30 epochs (15k samples)

### Step 2: Build product embeddings
```bash
# For model_images (styles.csv dataset)
python app/clip_model/build_clip_embeddings.py --mode model_images

# For product variants (database products)
python app/clip_model/build_clip_embeddings.py --mode variants
```

## Inference

### Search by Image
```python
from app.clip_model.inference import ClothingCLIPInference
import numpy as np
from PIL import Image

# Load model
model = ClothingCLIPInference("backend/app/clip_model/checkpoints/best_model.pt")

# Load product embeddings
data = np.load("backend/app/clip_model/clip_product_embeddings.npz")
product_ids = data["ids"]
product_embeddings = data["embeddings"]

# Search
query_image = Image.open("query.jpg")
results = model.search_by_image(query_image, product_embeddings, product_ids, top_k=20)

for product_id, score in results:
    print(f"{product_id}: {score:.4f}")
```

### Search by Text
```python
# Text query
results = model.search_by_text(
    "blue denim jeans casual",
    product_embeddings,
    product_ids,
    top_k=20
)

for product_id, score in results:
    print(f"{product_id}: {score:.4f}")
```

### Encode Images/Text
```python
# Encode single image
img_embedding = model.encode_image_from_path("image.jpg")

# Encode from bytes (e.g., uploaded file)
with open("image.jpg", "rb") as f:
    img_bytes = f.read()
img_embedding = model.encode_image_from_bytes(img_bytes)

# Encode text
text_embedding = model.encode_text("red cotton t-shirt")

# Compute similarity
similarity = np.dot(img_embedding, text_embedding)
```

## Integration with Existing System

Replace ResNet-based search in `backend/app/search.py`:

```python
from app.clip_model.inference import get_inference_model, search_image, search_text

# Load CLIP model (lazy singleton)
clip_model = get_inference_model()

# Load CLIP embeddings
clip_data = np.load("app/clip_model/clip_variant_embeddings.npz")
clip_variant_ids = clip_data["variant_ids"]
clip_embeddings = clip_data["embeddings"]

def find_similar_variant_ids_clip(img_bytes: bytes, top_k: int = 40):
    """CLIP-based image search."""
    results = search_image(img_bytes, clip_embeddings, clip_variant_ids, top_k)
    best_score = results[0][1] if results else 0.0
    return results, best_score

def find_by_text_query(query: str, top_k: int = 40):
    """Text-based search (new capability!)."""
    return search_text(query, clip_embeddings, clip_variant_ids, top_k)
```

## Model Performance

Expected metrics after 30 epochs on 15k samples:
- **Training accuracy**: 85-90%
- **Validation accuracy**: 75-85%
- **Validation loss**: 0.5-1.0

**Accuracy** = % of times the model correctly matches image to its text description in a batch.

## Advantages Over ResNet-50

1. **Text search**: Can search by natural language queries ("blue denim jeans")
2. **Joint embedding space**: Images and text are directly comparable
3. **Clothing-optimized**: Trained specifically on your clothing dataset
4. **Smaller model**: 2M params vs 25M (ResNet-50)
5. **Better semantic matching**: Learns color, fabric, category relationships

## File Structure

```
backend/app/clip_model/
├── __init__.py
├── model.py                    # Model architecture
├── dataset.py                  # Dataset + tokenizer
├── loss.py                     # Contrastive loss
├── train.py                    # Training script
├── inference.py                # Inference utilities
├── build_clip_embeddings.py    # Build product index
├── README.md                   # This file
└── checkpoints/
    ├── best_model.pt           # Best validation checkpoint
    └── final_model.pt          # Final epoch checkpoint
```

## Hyperparameter Tuning

If results are suboptimal:

- **Overfitting** (train acc >> val acc):
  - Increase weight_decay (0.01 → 0.05)
  - Add more augmentation
  - Reduce model size (embed_dim 256 → 128)

- **Underfitting** (both accuracies low):
  - Increase model capacity (embed_dim 256 → 512)
  - Train longer (30 → 50 epochs)
  - Increase learning rate (1e-3 → 3e-3)

- **Slow convergence**:
  - Increase batch size (64 → 128) for more negatives
  - Adjust temperature initialization

## Production Deployment

1. **Model serving**: Load once at startup (singleton pattern in inference.py)
2. **Embedding cache**: Precompute all product embeddings, store in .npz
3. **Search latency**: 
   - Encoding: ~10ms per image/text on CPU
   - Similarity search: <1ms for 10k products (numpy dot product)
4. **Memory**: ~10MB for model + 1MB per 1k products (256-dim embeddings)

## Citation

Based on CLIP architecture:
```
Radford et al. "Learning Transferable Visual Models From Natural Language Supervision" (2021)
```

Adapted for clothing e-commerce with custom CNN and optimized for small datasets.

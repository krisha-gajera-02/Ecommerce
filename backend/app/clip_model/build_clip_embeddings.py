"""
Build and save product embeddings using the trained CLIP model.

Run after training:
    python app/clip_model/build_clip_embeddings.py

Produces: app/clip_model/clip_product_embeddings.npz
"""

import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from app.clip_model.inference import ClothingCLIPInference

CHECKPOINT_PATH = os.path.join(Path(__file__).parent, "checkpoints", "best_model.pt")
IMAGES_DIR = os.path.join(Path(__file__).parent.parent.parent, "model_images")
OUT_PATH = os.path.join(Path(__file__).parent, "clip_product_embeddings.npz")


def build_from_model_images():
    """Build embeddings from model_images directory (styles.csv images)."""
    import pandas as pd

    CSV_PATH = os.path.join(Path(__file__).parent.parent.parent, "styles.csv")

    if not os.path.exists(CHECKPOINT_PATH):
        print(f"\n[ERROR] No trained model found at:\n  {CHECKPOINT_PATH}")
        print("\nYou need to train the model first. Run:")
        print("  python backend/app/clip_model/train.py --csv backend/styles.csv --images backend/model_images")
        return

    model = ClothingCLIPInference(CHECKPOINT_PATH)

    df = pd.read_csv(CSV_PATH, on_bad_lines="skip")
    ids = df["id"].astype(str).tolist()

    valid_ids = [i for i in ids if os.path.exists(os.path.join(IMAGES_DIR, f"{i}.jpg"))]
    image_paths = [os.path.join(IMAGES_DIR, f"{i}.jpg") for i in valid_ids]

    print(f"Building embeddings for {len(valid_ids)} images...")
    embeddings = model.batch_encode_images(image_paths, batch_size=64)

    np.savez(OUT_PATH, ids=np.array(valid_ids), embeddings=embeddings)
    print(f"✓ Saved {len(valid_ids)} embeddings → {OUT_PATH}")


def build_from_product_variants():
    """Build embeddings from product variant images in the database."""
    from app.database import SessionLocal
    from app.models import ProductVariant

    # images/ is at the workspace root, two levels above backend/
    PRODUCT_IMAGES_DIR = os.path.normpath(
        os.path.join(Path(__file__).parent.parent.parent, "..", "images")
    )
    PRODUCT_OUT_PATH = os.path.join(Path(__file__).parent, "clip_variant_embeddings.npz")

    if not os.path.exists(CHECKPOINT_PATH):
        print(f"\n[ERROR] No trained model found at:\n  {CHECKPOINT_PATH}")
        print("\nTrain first: python backend/app/clip_model/train.py --csv backend/styles.csv --images backend/model_images")
        return

    print(f"Looking for images in: {PRODUCT_IMAGES_DIR}")
    model = ClothingCLIPInference(CHECKPOINT_PATH)

    db = SessionLocal()
    try:
        variants = db.query(ProductVariant).filter(ProductVariant.is_deleted == False).all()
    finally:
        db.close()

    variant_ids = []
    image_paths = []

    for v in variants:
        if not v.image:
            continue
        filename = v.image.split("/images/")[-1]
        img_path = os.path.join(PRODUCT_IMAGES_DIR, filename)
        if os.path.exists(img_path):
            variant_ids.append(str(v.variant_id))
            image_paths.append(img_path)
        else:
            print(f"  Missing: {img_path}")

    print(f"Building embeddings for {len(variant_ids)} product variants...")
    if not variant_ids:
        print("No product variant images found.")
        return

    embeddings = model.batch_encode_images(image_paths, batch_size=32)
    np.savez(PRODUCT_OUT_PATH, variant_ids=np.array(variant_ids), embeddings=embeddings)
    print(f"✓ Saved {len(variant_ids)} variant embeddings → {PRODUCT_OUT_PATH}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["model_images", "variants"], default="model_images")
    args = parser.parse_args()

    if args.mode == "model_images":
        build_from_model_images()
    else:
        build_from_product_variants()

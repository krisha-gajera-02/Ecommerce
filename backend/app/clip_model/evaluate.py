"""
Evaluate both models:
1. Clothing Detector  - binary classifier (clothing vs non-clothing)
2. CLIP Search Model  - image-text similarity / retrieval accuracy

Run: python app/clip_model/evaluate.py
"""

import sys, os, io, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import torch
import numpy as np
from PIL import Image
import pandas as pd
from tqdm import tqdm

# ─────────────────────────────────────────────────────────────────────────────
# PATHS
# ─────────────────────────────────────────────────────────────────────────────
BASE        = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMAGES_DIR  = os.path.join(BASE, "model_images")
CSV_PATH    = os.path.join(BASE, "styles.csv")
CLIP_CKPT   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "checkpoints", "best_model.pt")
DET_CKPT    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "checkpoints", "detector.pt")


# ─────────────────────────────────────────────────────────────────────────────
# 1. CLOTHING DETECTOR EVALUATION
# ─────────────────────────────────────────────────────────────────────────────

def evaluate_detector(n_samples=500):
    print("=" * 60)
    print("CLOTHING DETECTOR EVALUATION")
    print("=" * 60)

    from app.clip_model.clothing_detector import is_clothing_image

    df = pd.read_csv(CSV_PATH, on_bad_lines="skip")
    clothing_ids = set(df["id"].astype(str).tolist())
    all_files    = [f for f in os.listdir(IMAGES_DIR) if f.endswith(".jpg")]

    clothing_files     = [f for f in all_files if f.replace(".jpg","") in clothing_ids]
    non_clothing_files = [f for f in all_files if f.replace(".jpg","") not in clothing_ids]

    import random
    random.seed(42)
    clothing_sample     = random.sample(clothing_files,     min(n_samples, len(clothing_files)))
    non_clothing_sample = random.sample(non_clothing_files, min(n_samples, len(non_clothing_files)))

    print(f"Evaluating on {len(clothing_sample)} clothing + {len(non_clothing_sample)} non-clothing images\n")

    # Clothing: expect True
    tp, fn = 0, 0
    clothing_confs = []
    for f in tqdm(clothing_sample, desc="Clothing images"):
        data = open(os.path.join(IMAGES_DIR, f), "rb").read()
        result, conf = is_clothing_image(data)
        clothing_confs.append(conf)
        if result: tp += 1
        else:      fn += 1

    # Non-clothing: expect False
    tn, fp = 0, 0
    non_clothing_confs = []
    for f in tqdm(non_clothing_sample, desc="Non-clothing images"):
        data = open(os.path.join(IMAGES_DIR, f), "rb").read()
        result, conf = is_clothing_image(data)
        non_clothing_confs.append(conf)
        if not result: tn += 1
        else:          fp += 1

    total     = tp + tn + fp + fn
    accuracy  = (tp + tn) / total
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1        = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

    print(f"\n{'─'*40}")
    print(f"  Threshold          : 0.25")
    print(f"  Total samples      : {total}")
    print(f"  True Positives     : {tp}  (clothing correctly detected)")
    print(f"  True Negatives     : {tn}  (non-clothing correctly rejected)")
    print(f"  False Positives    : {fp}  (non-clothing wrongly accepted)")
    print(f"  False Negatives    : {fn}  (clothing wrongly rejected)")
    print(f"{'─'*40}")
    print(f"  Accuracy           : {accuracy*100:.2f}%")
    print(f"  Precision          : {precision*100:.2f}%")
    print(f"  Recall             : {recall*100:.2f}%")
    print(f"  F1 Score           : {f1*100:.2f}%")
    print(f"{'─'*40}")
    print(f"  Avg conf (clothing)    : {np.mean(clothing_confs):.4f}")
    print(f"  Avg conf (non-cloth)   : {np.mean(non_clothing_confs):.4f}")
    print(f"  Min conf (clothing)    : {np.min(clothing_confs):.4f}")
    print(f"  Max conf (non-cloth)   : {np.max(non_clothing_confs):.4f}")

    return accuracy, precision, recall, f1


# ─────────────────────────────────────────────────────────────────────────────
# 2. CLIP MODEL EVALUATION
# ─────────────────────────────────────────────────────────────────────────────

def evaluate_clip(n_samples=500):
    print("\n" + "=" * 60)
    print("CLIP MODEL EVALUATION")
    print("=" * 60)

    from app.clip_model.inference import ClothingCLIPInference
    from app.clip_model.dataset import SimpleTokenizer

    model = ClothingCLIPInference(CLIP_CKPT)

    df = pd.read_csv(CSV_PATH, on_bad_lines="skip")
    text_cols = ["gender", "subCategory", "articleType", "baseColour", "usage"]
    df["text"] = df[text_cols].fillna("").agg(" ".join, axis=1)
    df["img_path"] = df["id"].astype(str).apply(lambda x: os.path.join(IMAGES_DIR, f"{x}.jpg"))
    df = df[df["img_path"].apply(os.path.exists)].reset_index(drop=True)

    import random
    random.seed(42)
    sample_df = df.sample(min(n_samples, len(df)), random_state=42).reset_index(drop=True)

    print(f"Evaluating on {len(sample_df)} image-text pairs\n")

    # Build embeddings for the sample
    img_embs  = []
    text_embs = []

    for _, row in tqdm(sample_df.iterrows(), total=len(sample_df), desc="Encoding"):
        img_emb  = model.encode_image_from_path(row["img_path"])
        text_emb = model.encode_text(row["text"])
        img_embs.append(img_emb)
        text_embs.append(text_emb)

    img_matrix  = np.stack(img_embs)   # (N, D)
    text_matrix = np.stack(text_embs)  # (N, D)

    # Similarity matrix (N x N)
    sim_matrix = img_matrix @ text_matrix.T  # cosine similarity

    N = len(sample_df)

    # Top-K retrieval accuracy
    def topk_accuracy(matrix, k):
        correct = 0
        for i in range(N):
            top_k = np.argsort(matrix[i])[::-1][:k]
            if i in top_k:
                correct += 1
        return correct / N

    # Mean Reciprocal Rank
    def mean_reciprocal_rank(matrix):
        mrr = 0.0
        for i in range(N):
            ranked = np.argsort(matrix[i])[::-1]
            rank = np.where(ranked == i)[0][0] + 1  # 1-indexed
            mrr += 1.0 / rank
        return mrr / N

    # Image → Text retrieval
    top1_i2t  = topk_accuracy(sim_matrix, 1)
    top5_i2t  = topk_accuracy(sim_matrix, 5)
    top10_i2t = topk_accuracy(sim_matrix, 10)
    mrr_i2t   = mean_reciprocal_rank(sim_matrix)

    # Text → Image retrieval
    top1_t2i  = topk_accuracy(sim_matrix.T, 1)
    top5_t2i  = topk_accuracy(sim_matrix.T, 5)
    top10_t2i = topk_accuracy(sim_matrix.T, 10)
    mrr_t2i   = mean_reciprocal_rank(sim_matrix.T)

    # Average similarity of correct pairs vs random pairs
    correct_sims = [sim_matrix[i, i] for i in range(N)]
    all_sims     = sim_matrix.flatten()
    diag_mask    = np.eye(N, dtype=bool)
    wrong_sims   = sim_matrix[~diag_mask]

    print(f"{'─'*40}")
    print(f"  Samples evaluated  : {N}")
    print(f"{'─'*40}")
    print(f"  Image → Text Retrieval:")
    print(f"    Top-1  Accuracy  : {top1_i2t*100:.2f}%")
    print(f"    Top-5  Accuracy  : {top5_i2t*100:.2f}%")
    print(f"    Top-10 Accuracy  : {top10_i2t*100:.2f}%")
    print(f"    MRR              : {mrr_i2t:.4f}")
    print(f"  Text → Image Retrieval:")
    print(f"    Top-1  Accuracy  : {top1_t2i*100:.2f}%")
    print(f"    Top-5  Accuracy  : {top5_t2i*100:.2f}%")
    print(f"    Top-10 Accuracy  : {top10_t2i*100:.2f}%")
    print(f"    MRR              : {mrr_t2i:.4f}")
    print(f"{'─'*40}")
    print(f"  Avg similarity (correct pairs) : {np.mean(correct_sims):.4f}")
    print(f"  Avg similarity (wrong pairs)   : {np.mean(wrong_sims):.4f}")
    print(f"  Separation gap                 : {np.mean(correct_sims) - np.mean(wrong_sims):.4f}")

    return {
        "top1_i2t": top1_i2t, "top5_i2t": top5_i2t, "top10_i2t": top10_i2t,
        "top1_t2i": top1_t2i, "top5_t2i": top5_t2i, "top10_t2i": top10_t2i,
        "mrr_i2t": mrr_i2t,   "mrr_t2i": mrr_t2i,
    }


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    t0 = time.time()

    det_acc, det_prec, det_rec, det_f1 = evaluate_detector(n_samples=500)
    clip_metrics = evaluate_clip(n_samples=500)

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Clothing Detector  Accuracy  : {det_acc*100:.2f}%")
    print(f"  Clothing Detector  F1 Score  : {det_f1*100:.2f}%")
    print(f"  CLIP  Image→Text   Top-1     : {clip_metrics['top1_i2t']*100:.2f}%")
    print(f"  CLIP  Image→Text   Top-5     : {clip_metrics['top5_i2t']*100:.2f}%")
    print(f"  CLIP  Text→Image   Top-1     : {clip_metrics['top1_t2i']*100:.2f}%")
    print(f"  CLIP  Text→Image   Top-5     : {clip_metrics['top5_t2i']*100:.2f}%")
    print(f"\n  Total eval time: {time.time()-t0:.1f}s")

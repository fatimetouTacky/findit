import torch
import torch.nn.functional as F


# Experimental configuration
CLIP_WEIGHT = 0.2
DINO_WEIGHT = 0.8
MATCH_THRESHOLD = 0.35


# Calculate cosine similarity
def cosine_similarity(vector1, vector2):

    tensor1 = torch.tensor(vector1, dtype=torch.float32)
    tensor2 = torch.tensor(vector2, dtype=torch.float32)

    return F.cosine_similarity(
        tensor1,
        tensor2,
        dim=0
    ).item()


# Compare two image embeddings
def compare_embeddings(embedding1, embedding2):

    clip_score = cosine_similarity(
        embedding1["clip_embedding"],
        embedding2["clip_embedding"]
    )

    dino_score = cosine_similarity(
        embedding1["dino_embedding"],
        embedding2["dino_embedding"]
    )

    hybrid_score = (
        CLIP_WEIGHT * clip_score
        + DINO_WEIGHT * dino_score
    )

    return {
        "clip_similarity": round(clip_score, 4),
        "dino_similarity": round(dino_score, 4),
        "hybrid_similarity": round(hybrid_score, 4),
        "threshold": MATCH_THRESHOLD,
        "potential_match": hybrid_score >= MATCH_THRESHOLD
    }
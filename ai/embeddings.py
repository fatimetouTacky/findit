import torch
import torch.nn.functional as F

from PIL import Image

from models import (
    clip_model,
    clip_processor,
    dino_model,
    dino_processor,
    device
)


# Extract CLIP embedding
@torch.inference_mode()
def get_clip_embedding(image: Image.Image):

    inputs = clip_processor(
        images=image,
        return_tensors="pt"
    ).to(device)

    outputs = clip_model.get_image_features(**inputs)

    features = (
        outputs if torch.is_tensor(outputs)
        else outputs.pooler_output
    )

    return F.normalize(features, dim=-1)


# Extract DINOv2 embedding
@torch.inference_mode()
def get_dino_embedding(image: Image.Image):

    inputs = dino_processor(
        images=image,
        return_tensors="pt"
    ).to(device)

    outputs = dino_model(**inputs)

    features = outputs.last_hidden_state[:, 0, :]

    return F.normalize(features, dim=-1)


# Extract both embeddings
def extract_embeddings(image: Image.Image):

    image = image.convert("RGB")

    clip_vector = get_clip_embedding(image)
    dino_vector = get_dino_embedding(image)

    return {
        "clip_embedding": clip_vector.squeeze(0).cpu().tolist(),
        "dino_embedding": dino_vector.squeeze(0).cpu().tolist()
    }
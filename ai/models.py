import torch
from transformers import (
    CLIPModel,
    CLIPProcessor,
    AutoImageProcessor,
    AutoModel
)

# Select computing device
device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print(f"Using device: {device}")

# Load CLIP
print("Loading CLIP...")

clip_name = "openai/clip-vit-base-patch32"

clip_processor = CLIPProcessor.from_pretrained(clip_name)

clip_model = CLIPModel.from_pretrained(clip_name)
clip_model = clip_model.to(device)
clip_model.eval()

print("CLIP loaded successfully!")

# Load DINOv2
print("Loading DINOv2...")

dino_name = "facebook/dinov2-base"

dino_processor = AutoImageProcessor.from_pretrained(dino_name)

dino_model = AutoModel.from_pretrained(dino_name)
dino_model = dino_model.to(device)
dino_model.eval()

print("DINOv2 loaded successfully!")

print("All AI models are ready!")
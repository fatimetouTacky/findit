from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from PIL import Image, ImageOps
from io import BytesIO
from typing import Literal

from embeddings import extract_embeddings
from similarity import compare_embeddings
from matching import register_item, get_all_items


# Initialize FastAPI
app = FastAPI(
    title="FindIt AI API",
    description="AI-powered lost and found matching system",
    version="1.1.0"
)


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to FindIt AI API"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "FindIt AI"
    }


# Read and validate uploaded images
def read_image(file: UploadFile):

    contents = file.file.read(10 * 1024 * 1024 + 1)

    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Image exceeds 10 MB"
        )

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="Empty image file"
        )

    try:
        with Image.open(BytesIO(contents)) as img:

            if img.format not in ["JPEG", "PNG", "WEBP"]:
                raise HTTPException(
                    status_code=400,
                    detail="Unsupported image format"
                )

            if img.width * img.height > 25_000_000:
                raise HTTPException(
                    status_code=413,
                    detail="Image resolution too high"
                )

            image = ImageOps.exif_transpose(img).convert("RGB")

    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(
            status_code=400,
            detail="Invalid image"
        )

    return image, len(contents)


# Upload image endpoint
@app.post("/upload")
def upload_image(file: UploadFile = File(...)):

    image, size = read_image(file)

    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "size_bytes": size,
        "message": "Image received successfully"
    }


# Extract AI embeddings
@app.post("/embed")
def embed_image(file: UploadFile = File(...)):

    image, _ = read_image(file)

    embeddings = extract_embeddings(image)

    return {
        "filename": file.filename,
        "clip_dimensions": len(embeddings["clip_embedding"]),
        "dino_dimensions": len(embeddings["dino_embedding"]),
        "clip_embedding": embeddings["clip_embedding"],
        "dino_embedding": embeddings["dino_embedding"]
    }


# Compare two images
@app.post("/compare")
def compare_images(
    file1: UploadFile = File(...),
    file2: UploadFile = File(...)
):

    image1, _ = read_image(file1)
    image2, _ = read_image(file2)

    embedding1 = extract_embeddings(image1)
    embedding2 = extract_embeddings(image2)

    result = compare_embeddings(
        embedding1,
        embedding2
    )

    return {
        "image_1": file1.filename,
        "image_2": file2.filename,
        **result
    }


# Register an object and automatically find matches
@app.post("/match")
def match_item(
    name: str = Form(..., min_length=1, max_length=150),
    item_type: Literal["lost", "found"] = Form(...),
    category: str = Form(..., min_length=1, max_length=50),
    file: UploadFile = File(...)
):

    # Validate input
    name = name.strip()
    category = category.strip().lower()

    if not name or not category:
        raise HTTPException(
            status_code=400,
            detail="Name and category are required"
        )

    # Read uploaded image
    image, _ = read_image(file)

    # Extract CLIP and DINOv2 embeddings
    embeddings = extract_embeddings(image)

    # Register item and search for matches
    result = register_item(
        name=name,
        item_type=item_type,
        category=category,
        embeddings=embeddings
    )

    return result


# Retrieve all registered objects
@app.get("/items")
def list_items():

    items = get_all_items()

    return {
        "total_items": len(items),
        "items": items
    }
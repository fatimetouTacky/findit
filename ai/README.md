# FindIt AI

FindIt uses image similarity to suggest matches between lost and found reports. When someone registers a found laptop, the service compares its photo with active lost-laptop reports and returns the closest candidates. The same search runs in reverse when someone registers a lost item.

**Version 1.1.0 · Local prototype** — FastAPI, PyTorch, Hugging Face Transformers and Pillow. Reports live in one Python process. Restarting or reloading the server clears all reports. A match is a suggestion for human review and cannot establish ownership.

## Run locally

The project was developed on Windows with Python 3.14.3. Use the versions in [requirements.txt](requirements.txt). The first launch needs internet access and space for both model downloads. PyTorch uses CUDA when available and otherwise runs on the CPU.

From the repository root on the `feature/ai` branch, run these commands in PowerShell. Skip environment creation if you already have `ai/.venv`.

```powershell
Set-Location ai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Wait for `Application startup complete`. Open [Swagger UI](http://127.0.0.1:8000/docs) or [check service health](http://127.0.0.1:8000/health). No database or `.env` file is required. Use one worker so all requests share the same reports. During development, append `--reload` if you want edits to restart the service.

## Try a complete match

In Swagger, expand an endpoint and select **Try it out**. Start with an empty server and keep it running throughout the test.

1. Submit `POST /match` with `Lost Laptop`, `lost`, `laptop` and a photo. Expect item 1 with zero matches.
2. Submit another `POST /match` with `Found Laptop`, `found`, `laptop` and the same file. Expect item 2 to return item 1 with similarity near 1.0.
3. Run `GET /items`. Expect two reports. The list omits embeddings.
4. Try another photo of the same laptop and then a different laptop using `POST /compare`. Compare the scores without creating more reports.

For a repeatable command-line test, open a second PowerShell terminal in the directory containing `laptop.jpg`. Run this on a fresh server as an alternative to steps 1–3.

```powershell
$api = "http://127.0.0.1:8000"
curl.exe -F "name=Lost Laptop" -F "item_type=lost" -F "category=laptop" -F "file=@laptop.jpg" "$api/match"
curl.exe -F "name=Found Laptop" -F "item_type=found" -F "category=laptop" -F "file=@laptop.jpg" "$api/match"
Invoke-RestMethod "$api/items" | ConvertTo-Json -Depth 5
```

## API reference

All POST requests use `multipart/form-data`. Responses are JSON. See the [OpenAPI schema](http://127.0.0.1:8000/openapi.json) for request definitions.

| Method | Path | Required fields | Response |
| --- | --- | --- | --- |
| GET | `/` | None | Welcome message |
| GET | `/health` | None | Service name and status |
| POST | `/upload` | `file` | Filename, supplied content type, byte count and confirmation |
| POST | `/embed` | `file` | Filename, both dimension counts and both embedding arrays |
| POST | `/compare` | `file1`, `file2` | Filenames, three scores, threshold and `potential_match` |
| POST | `/match` | `name`, `item_type`, `category`, `file` | Newly registered report and ranked candidates |
| GET | `/items` | None | `total_items` and report metadata |

Only `/match` creates a report. Every successful submission creates a new ID, even if a client repeats a request. The service retains metadata and embeddings in memory. It does not archive uploaded images or send notifications.

### Publishing fields

| Field | Accepted value |
| --- | --- |
| `name` | Required text, 1–150 characters, nonblank after trimming |
| `item_type` | Exactly `lost` or `found` |
| `category` | Required text, 1–50 characters, trimmed and lowercased |
| `file` | One JPEG, PNG or WebP image, up to 10 MiB and 25 million pixels |

Use consistent category names across clients. For example, `Laptop` and `laptop` match after normalization, while `computer` is a separate category. The caller supplies the category. The model does not infer it.

### Example response from a two-photo test

```json
{
  "item_id": 2,
  "name": "found Laptop",
  "type": "found",
  "category": "laptop",
  "status": "active",
  "matches_found": 1,
  "matches": [
    {
      "item_id": 1,
      "name": "Lost Laptop",
      "category": "laptop",
      "type": "lost",
      "clip_similarity": 0.743,
      "dino_similarity": 0.4233,
      "hybrid_similarity": 0.4872
    }
  ]
}
```

A successful request can return an empty `matches` array. The new report remains available for later searches. Candidate records use `item_id`, while records in `GET /items` use `id`.

## How matching works

| Encoder | Model identifier | Output per photo |
| --- | --- | --- |
| CLIP | `openai/clip-vit-base-patch32` | 512 projected image features |
| DINOv2 | `facebook/dinov2-base` | 768 features from the first token |

Pillow applies EXIF orientation and converts the photo to RGB. Each encoder produces an L2-normalized vector. The service extracts both vectors once per new report and reuses the stored vectors for candidate comparisons.

1. Keep active reports of the opposite type with the same normalized category.
2. Compute cosine similarity separately for each encoder.
3. Calculate `hybrid = 0.20 × CLIP + 0.80 × DINOv2`.
4. Keep candidates whose unrounded hybrid score is at least `0.35`. Return scores rounded to four decimal places, ordered by descending displayed hybrid score.

The weights and threshold are experimental settings in [similarity.py](similarity.py). A score of 0.4872 is a similarity measure, not a 48.72% probability of identity. Names, descriptions, dates and locations do not affect the score.

## Code map

| File | Responsibility |
| --- | --- |
| [main.py](main.py) | Routes, form validation, image decoding and response construction |
| [models.py](models.py) | Device selection and pretrained model loading |
| [embeddings.py](embeddings.py) | Image preprocessing, inference and vector normalization |
| [similarity.py](similarity.py) | Cosine scores, weights and threshold decision |
| [matching.py](matching.py) | In-memory registration, locking, candidate filtering and ranking |

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Cannot import `main` or a local module | Start Uvicorn from the `ai` directory using the virtual environment shown above. |
| First startup takes time | Check the terminal for model download progress and wait for both encoders to load. |
| HTTP 400 | Check for an empty, corrupt or unsupported image, or blank name or category. |
| HTTP 413 | Reduce the image byte size or pixel count. |
| HTTP 422 | Check required form fields, field lengths and the spelling of `item_type`. |
| Reports disappear | Check for a restart, automatic reload or multiple workers. |
| No candidates | Check `GET /items`, opposite types and category spelling. Use `/compare` to inspect the scores separately. |

## Backend integration plan

The current API is for local testing. It has no authentication, persistent storage or report ownership checks. Keep it private and use test images.

For the planned PostgreSQL and pgvector integration, the website backend should own permanent report IDs, image storage, access control and notifications. A proposed publication flow is to call `/embed` once per image and store the vectors alongside the image ID.

| Response field | Proposed database type |
| --- | --- |
| `clip_embedding` | `vector(512)` |
| `dino_embedding` | `vector(768)` |

Record encoder versions and preprocessing settings with stored vectors. Use the website’s report IDs to prevent duplicate processing on retries. Apply the same eligibility rules and scoring formula to persisted candidates, then let users review suggestions. The prototype’s local IDs can reset and must stay separate from permanent report IDs.

## Evaluation plan

The planned dataset contains 150 photos of 30 physical objects across 10 categories. Each object has five views. Include visually similar objects in each category and queries with no true match.

Compare CLIP alone, DINOv2 alone and the hybrid on identical queries. Keep tuning and final evaluation objects separate, exclude the query photo itself, and keep another view of each positive query object in the search gallery. Report Recall@1 and Recall@5 for retrieval, plus precision, recall and F1 for threshold decisions. The example above demonstrates a working request. Overall accuracy remains unmeasured.

from similarity import compare_embeddings
from threading import Lock


# Temporary database for local testing
items_database = []

database_lock = Lock()


# Find potential matches
def find_matches(new_item, database):

    matches = []

    for item in database:

        # Skip the same item
        if item["id"] == new_item["id"]:
            continue

        # Only compare lost with found
        if item["type"] == new_item["type"]:
            continue

        # Only compare objects of the same category
        if item["category"] != new_item["category"]:
            continue

        # Ignore inactive posts
        if item["status"] != "active":
            continue

        # Compare embeddings
        result = compare_embeddings(
            new_item["embeddings"],
            item["embeddings"]
        )

        # Ignore weak matches
        if not result["potential_match"]:
            continue

        matches.append({
            "item_id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "type": item["type"],
            "clip_similarity": result["clip_similarity"],
            "dino_similarity": result["dino_similarity"],
            "hybrid_similarity": result["hybrid_similarity"]
        })

    # Sort from highest to lowest similarity
    matches.sort(
        key=lambda x: x["hybrid_similarity"],
        reverse=True
    )

    return matches


# Register a new object
def register_item(name, item_type, category, embeddings):

    if item_type not in ["lost", "found"]:
        raise ValueError("Invalid item type")

    name = name.strip()
    category = category.strip().lower()

    if not name or not category:
        raise ValueError("Name and category are required")

    with database_lock:

        new_item = {
            "id": len(items_database) + 1,
            "name": name,
            "type": item_type,
            "category": category,
            "status": "active",
            "embeddings": embeddings
        }

        matches = find_matches(
            new_item,
            items_database
        )

        items_database.append(new_item)

        return {
            "item_id": new_item["id"],
            "name": name,
            "type": item_type,
            "category": category,
            "status": "active",
            "matches_found": len(matches),
            "matches": matches
        }


# Get registered items without their embeddings
def get_all_items():

    with database_lock:
        return [
            {
                "id": item["id"],
                "name": item["name"],
                "type": item["type"],
                "category": item["category"],
                "status": item["status"]
            }
            for item in items_database
        ]
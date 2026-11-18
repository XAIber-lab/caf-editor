import os
import json
import shutil
from tqdm import tqdm
from collections import Counter

DATASET_ROOT = "CHART-Synthetic"
JSON_DIR = os.path.join(DATASET_ROOT, "train_json_gt/json_gt")

# Trova automaticamente images_a ... images_j
IMAGE_BASE_DIRS = [
    os.path.join(DATASET_ROOT, d, "images")
    for d in os.listdir(DATASET_ROOT)
    if d.startswith("images_")
]

OUTPUT_DIR = "filtered_dataset"

# Mappatura finale (bar unificato)
TARGET_CHARTS = {
    "Pie": "pie",
    "Line": "line",
    "Scatter": "scatter",
    "Grouped vertical bar": "bar",
    "Grouped horizontal bar": "bar",
    "Stacked vertical bar": "bar",
    "Stacked horizontal bar": "bar",
}

os.makedirs(OUTPUT_DIR, exist_ok=True)
for category in set(TARGET_CHARTS.values()):
    os.makedirs(os.path.join(OUTPUT_DIR, category), exist_ok=True)

counter = Counter()

def find_image(filename):
    for base_dir in IMAGE_BASE_DIRS:
        candidate = os.path.join(base_dir, filename)
        if os.path.exists(candidate):
            return candidate
    return None

for json_file in tqdm(os.listdir(JSON_DIR)):
    if not json_file.endswith(".json"):
        continue

    json_path = os.path.join(JSON_DIR, json_file)

    try:
        with open(json_path, "r") as f:
            data = json.load(f)

        chart_type = data["task1"]["output"]["chart_type"]
    except:
        continue

    if chart_type in TARGET_CHARTS:
        image_filename = json_file.replace(".json", ".png")
        image_path = find_image(image_filename)

        if image_path:
            final_category = TARGET_CHARTS[chart_type]
            target_folder = os.path.join(OUTPUT_DIR, final_category)
            shutil.copy(image_path, target_folder)
            counter[final_category] += 1

print("\nDataset filtrato:")
print(counter)
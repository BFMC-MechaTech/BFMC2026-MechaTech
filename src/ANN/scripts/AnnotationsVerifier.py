import os

LABELS_PATH = r"datasets\training_dataset_v1.1\train\labels"

def check_annotations_for_bboxes_only():
    for filename in os.listdir(LABELS_PATH):
        if filename.endswith(".txt"):
            file_path = os.path.join(LABELS_PATH, filename)
            with open(file_path, 'r') as file:
                lines = file.readlines()
                for line_num, line in enumerate(lines, start=1):
                    values = line.strip().split()
                    if len(values) != 5:
                        print(f"File '{filename}', line {line_num}: Contains {len(values)} values. This may contain segmentation data or incorrect format.")
                        break
                else:
                    print(f"File '{filename}' contains only bounding boxes.")

check_annotations_for_bboxes_only()
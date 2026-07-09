from pathlib import Path

DATASET = r"D:\traffic_system\Motorcycle Helmet Detection.v2i.yolov11"

count0 = 0
count1 = 0
count2 = 0
count3 = 0

for split in ["train", "valid", "test"]:
    labels_dir = Path(DATASET) / split / "labels"

    for txt_file in labels_dir.glob("*.txt"):
        new_lines = []

        with open(txt_file, "r") as f:
            lines = f.readlines()

        for line in lines:
            parts = line.strip().split()

            if not parts:
                continue

            cls = int(parts[0])

            if cls == 0:
                count0 += 1
                parts[0] = "0"
                new_lines.append(" ".join(parts))

            elif cls == 1:
                count1 += 1
                parts[0] = "0"
                new_lines.append(" ".join(parts))

            elif cls == 2:
                count2 += 1
                continue

            elif cls == 3:
                count3 += 1
                parts[0] = "1"
                new_lines.append(" ".join(parts))

        with open(txt_file, "w") as f:
            f.write("\n".join(new_lines))

print("Class 0 found:", count0)
print("Class 1 found:", count1)
print("Class 2 found:", count2)
print("Class 3 found:", count3)
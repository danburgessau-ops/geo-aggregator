"""
Train YOLOv11 on RDD2022 road damage dataset.
Downloads directly from Figshare (free, no account required).

Usage:
  python train.py                        # download + convert + train (50 epochs)
  python train.py --skip-download        # if already downloaded
  python train.py --epochs 100 --model yolov8s.pt
  python train.py --country Japan        # train on one country subset only

RDD2022 classes (damage types):
  0: D00 — longitudinal crack
  1: D10 — transverse crack
  2: D20 — alligator crack
  3: D40 — pothole

After training, best weights: runs/detect/rdd2022/weights/best.pt
Use with pipeline:
  python run_pipeline.py --bbox "144.22,-36.82,144.34,-36.70" \\
    --weights runs/detect/rdd2022/weights/best.pt --limit 200
"""
import argparse
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


FIGSHARE_URL = "https://ndownloader.figshare.com/files/38030910"
DATASET_ZIP = "datasets/RDD2022_released_through_CRDDC2022.zip"
DATASET_DIR = "datasets/RDD2022_extracted"

# RDD2022 class mapping (PascalVOC name → YOLO integer class id)
CLASS_MAP = {
    "D00": 0,  # longitudinal crack
    "D10": 1,  # transverse crack
    "D20": 2,  # alligator crack
    "D40": 3,  # pothole
}
CLASS_NAMES = ["longitudinal_crack", "transverse_crack", "alligator_crack", "pothole"]

# Country names as they appear inside the zip
ALL_COUNTRIES = ["Japan", "India", "Czech", "Norway", "United_States", "China_Drone", "China_MotorBike"]


# ---------------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------------

def download_dataset(dest_zip: str):
    os.makedirs(os.path.dirname(dest_zip) or ".", exist_ok=True)
    if os.path.exists(dest_zip):
        print(f"Zip already exists: {dest_zip}  (skipping download)")
        return
    print(f"Downloading RDD2022 (~13 GB) from Figshare...")
    print("  This will take a while. wget will resume if interrupted.")
    subprocess.run(
        ["wget", "-c", "--show-progress", "-O", dest_zip, FIGSHARE_URL],
        check=True,
    )


def extract_dataset(zip_path: str, dest_dir: str, countries: list[str]):
    """Extract the nested zip structure using Python's zipfile (unzip can't read this file)."""
    dest = Path(dest_dir)
    # Check if already extracted by looking for at least one country dir
    if any((dest / c).exists() for c in countries):
        print(f"Dataset already extracted at {dest_dir}  (skipping)")
        return

    dest.mkdir(parents=True, exist_ok=True)
    print(f"Extracting {zip_path}  (nested zip format, using Python zipfile)...")
    tmp_dir = dest / "_tmp_inner"
    tmp_dir.mkdir(exist_ok=True)

    with zipfile.ZipFile(zip_path) as outer:
        inner_zips = [n for n in outer.namelist() if n.endswith(".zip")]
        for inner_name in inner_zips:
            country = Path(inner_name).stem  # e.g. "Japan"
            if country not in countries:
                print(f"  Skipping {country} (not in selected countries)")
                continue
            if (dest / country).exists():
                print(f"  {country}: already extracted, skipping")
                continue
            print(f"  Extracting {country}...", end=" ", flush=True)
            # Stream inner zip to a temp file on disk (avoids loading GB into RAM)
            tmp_zip = tmp_dir / f"{country}.zip"
            with outer.open(inner_name) as src, open(tmp_zip, "wb") as dst:
                while chunk := src.read(8 * 1024 * 1024):  # 8 MB chunks
                    dst.write(chunk)
            with zipfile.ZipFile(tmp_zip) as inner:
                inner.extractall(dest)
            tmp_zip.unlink()
            print("done")

    # Clean up temp dir
    if tmp_dir.exists():
        tmp_dir.rmdir()

    print("Extraction complete.")


# ---------------------------------------------------------------------------
# Convert PascalVOC XML → YOLO txt
# ---------------------------------------------------------------------------

def pascal_to_yolo(xml_path: Path, img_w: int, img_h: int) -> list[str]:
    """Parse one annotation XML, return YOLO label lines."""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    lines = []
    for obj in root.findall("object"):
        name = obj.find("name").text.strip()
        cls_id = CLASS_MAP.get(name)
        if cls_id is None:
            continue  # skip unknown/unlabelled classes
        bndbox = obj.find("bndbox")
        xmin = float(bndbox.find("xmin").text)
        ymin = float(bndbox.find("ymin").text)
        xmax = float(bndbox.find("xmax").text)
        ymax = float(bndbox.find("ymax").text)
        x_center = (xmin + xmax) / 2 / img_w
        y_center = (ymin + ymax) / 2 / img_h
        width    = (xmax - xmin) / img_w
        height   = (ymax - ymin) / img_h
        lines.append(f"{cls_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}")
    return lines


def get_image_size(img_path: Path) -> tuple[int, int]:
    from PIL import Image
    with Image.open(img_path) as im:
        return im.size  # (width, height)


def convert_country(country_dir: Path, yolo_img_dir: Path, yolo_lbl_dir: Path) -> int:
    """Convert one country's PascalVOC annotations to YOLO format. Returns count."""
    ann_dir = country_dir / "annotations" / "xmls"
    img_dir = country_dir / "images"
    if not ann_dir.exists() or not img_dir.exists():
        print(f"  WARNING: {country_dir.name} missing expected structure, skipping.")
        return 0

    yolo_img_dir.mkdir(parents=True, exist_ok=True)
    yolo_lbl_dir.mkdir(parents=True, exist_ok=True)

    converted = 0
    for xml_path in sorted(ann_dir.glob("*.xml")):
        stem = xml_path.stem
        img_path = img_dir / f"{stem}.jpg"
        if not img_path.exists():
            img_path = img_dir / f"{stem}.png"
        if not img_path.exists():
            continue

        try:
            w, h = get_image_size(img_path)
        except Exception:
            continue

        labels = pascal_to_yolo(xml_path, w, h)
        # Only include images that have at least one known damage annotation
        if not labels:
            continue

        # Symlink (or copy) image
        dest_img = yolo_img_dir / img_path.name
        if not dest_img.exists():
            os.symlink(img_path.resolve(), dest_img)

        # Write label file
        lbl_path = yolo_lbl_dir / f"{stem}.txt"
        lbl_path.write_text("\n".join(labels))
        converted += 1

    return converted


def convert_all(dataset_dir: str, yolo_dir: str, countries: list[str]) -> str:
    """Convert PascalVOC dataset to YOLO layout. Returns path to data.yaml."""
    rdd_root = Path(dataset_dir)
    yolo_root = Path(yolo_dir)

    if (yolo_root / "data.yaml").exists():
        print(f"YOLO dataset already exists at {yolo_dir}, skipping conversion.")
        return str(yolo_root / "data.yaml")

    print(f"Converting PascalVOC annotations to YOLO format...")
    total = 0
    for country in countries:
        # Structure: dest_dir/Country/train/images/ and dest_dir/Country/train/annotations/xmls/
        country_train = rdd_root / country / "train"
        if not country_train.exists():
            print(f"  WARNING: {country}/train not found, skipping")
            continue
        print(f"  {country}: ", end="", flush=True)

        # 90% train, 10% val split per country
        ann_dir = country_train / "annotations" / "xmls"
        img_dir = country_train / "images"
        xmls = sorted(ann_dir.glob("*.xml")) if ann_dir.exists() else []
        split_idx = max(1, int(len(xmls) * 0.9))
        train_xmls = xmls[:split_idx]
        val_xmls   = xmls[split_idx:]

        def convert_subset(xmls_subset, img_out, lbl_out):
            img_out.mkdir(parents=True, exist_ok=True)
            lbl_out.mkdir(parents=True, exist_ok=True)
            count = 0
            for xml_path in xmls_subset:
                stem = xml_path.stem
                img_path = img_dir / f"{stem}.jpg"
                if not img_path.exists():
                    img_path = img_dir / f"{stem}.png"
                if not img_path.exists():
                    continue
                try:
                    w, h = get_image_size(img_path)
                except Exception:
                    continue
                labels = pascal_to_yolo(xml_path, w, h)
                if not labels:
                    continue
                dest_img = img_out / img_path.name
                if not dest_img.exists():
                    os.symlink(img_path.resolve(), dest_img)
                (lbl_out / f"{stem}.txt").write_text("\n".join(labels))
                count += 1
            return count

        n_train = convert_subset(train_xmls, yolo_root / "images" / "train", yolo_root / "labels" / "train")
        n_val   = convert_subset(val_xmls,   yolo_root / "images" / "val",   yolo_root / "labels" / "val")
        print(f"{n_train} train, {n_val} val")
        total += n_train + n_val

    print(f"Conversion done. {total} labelled images total.")

    # Write data.yaml
    yaml_path = yolo_root / "data.yaml"
    yaml_path.write_text(
        f"path: {yolo_root.resolve()}\n"
        f"train: images/train\n"
        f"val:   images/val\n"
        f"nc: {len(CLASS_NAMES)}\n"
        f"names: {CLASS_NAMES}\n"
    )
    return str(yaml_path)


# ---------------------------------------------------------------------------
# Training
# ---------------------------------------------------------------------------

def train(yaml_path: str, model: str, epochs: int, imgsz: int, batch: int, device: str):
    try:
        from ultralytics import YOLO
    except ImportError:
        print("ERROR: ultralytics not installed.  pip install ultralytics")
        sys.exit(1)

    print(f"\nTraining: model={model} epochs={epochs} imgsz={imgsz} batch={batch} device={device}")
    yolo = YOLO(model)
    yolo.train(
        data=yaml_path,
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        device=device,
        project="runs/detect",
        name="rdd2022",
        exist_ok=True,
        # Augmentation
        hsv_h=0.015, hsv_s=0.7, hsv_v=0.4,
        fliplr=0.5, mosaic=1.0, degrees=5.0,
    )
    best = "runs/detect/rdd2022/weights/best.pt"
    print(f"\nTraining complete. Best weights saved to: {best}")
    return best


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Train YOLOv11 on RDD2022 (Figshare, free)")
    parser.add_argument("--skip-download", action="store_true",
                        help="Skip download if zip already exists")
    parser.add_argument("--country", nargs="+", default=ALL_COUNTRIES,
                        help=f"Countries to include. Default: all. Choices: {ALL_COUNTRIES}")
    parser.add_argument("--model",  default="yolo11s.pt",
                        help="Base weights: yolo11s.pt / yolo11m.pt / yolo11n.pt")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz",  type=int, default=640)
    parser.add_argument("--batch",  type=int, default=16,
                        help="Batch size (reduce if OOM)")
    parser.add_argument("--device", default="0",
                        help="0 = first GPU, cpu = CPU only")
    args = parser.parse_args()

    # Step 1: download
    if not args.skip_download:
        download_dataset(DATASET_ZIP)
    else:
        if not os.path.exists(DATASET_ZIP):
            print(f"ERROR: --skip-download set but {DATASET_ZIP} not found.")
            sys.exit(1)

    # Step 2: extract
    extract_dataset(DATASET_ZIP, DATASET_DIR, args.country)

    # Step 3: convert XML → YOLO
    yolo_dir = "datasets/rdd2022_yolo"
    yaml_path = convert_all(DATASET_DIR, yolo_dir, args.country)

    # Step 4: train
    train(yaml_path, args.model, args.epochs, args.imgsz, args.batch, args.device)


if __name__ == "__main__":
    main()

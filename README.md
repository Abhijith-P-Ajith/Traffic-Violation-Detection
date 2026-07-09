# Traffic Violation Detection System

A Python-based **traffic violation detection system** that analyzes traffic videos to detect vehicles, identify helmet and no-helmet riders, read number plates using OCR, estimate speed, and log violations through a modular pipeline.

This project was built as a computer vision application using **YOLO-based detection**, **OCR**, **tracking**, and **rule-based violation analysis**.

---

## Features

- **Helmet / No-Helmet Detection**
  - Detects riders and identifies whether a helmet is present.

- **License Plate Detection**
  - Detects number plate regions from vehicles.

- **OCR for Plate Reading**
  - Extracts vehicle registration text from detected plates.

- **Vehicle Tracking**
  - Tracks vehicles across frames to maintain consistent IDs.

- **Speed Estimation**
  - Estimates speed based on object movement across video frames.

- **Violation Detection**
  - Flags possible traffic violations such as:
    - riding without helmet
    - overspeeding
    - plate-based evidence collection

- **Dashboard / App Integration**
  - Includes scripts for generating dashboards and app-based interaction.

---

## Project Structure

```bash
traffic_system/
│
├── app.py                     # App / UI entry point
├── main.py                    # Main execution script
├── processor.py               # Core video processing pipeline
├── generate_dashboard.py      # Dashboard generation logic
├── convert_labels.py          # Label conversion / preprocessing utility
├── .gitignore                 # Git ignore rules
│
├── src/
│   ├── detector.py            # Main object / vehicle detection logic
│   ├── helmet.py              # Helmet / no-helmet detection logic
│   ├── ocr.py                 # OCR processing for number plates
│   ├── plate.py               # Number plate detection / handling
│   ├── rules.py               # Traffic violation rules
│   ├── speed.py               # Speed estimation logic
│   └── tracker.py             # Vehicle tracking logic
│
├── models/                    # Local model weights (not included in repo)
├── input/                     # Input videos/images (ignored in Git)
├── output/                    # Processed outputs (ignored in Git)
├── runs/                      # YOLO / inference output folders (ignored)
├── violations/                # Saved violation results (ignored)
└── README.md

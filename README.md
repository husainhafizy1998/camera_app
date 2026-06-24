# Camera Quality Analyzer CLI

A command-line tool for evaluating and ranking digital camera image quality using objective metrics.

## Features

- 📊 Scores images across 5 quality metrics: sharpness, contrast, color, exposure, noise
- 🏆 Ranks multiple cameras based on overall photo quality
- 📁 Supports batch processing of entire directories
- 💾 Exports results to CSV or JSON
- 📷 Reads EXIF metadata (camera make/model, ISO, f-number)

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/camera-quality-cli.git
cd camera-quality-cli
pip install -r requirements.txt
```

## Usage

### Analyze a single image
```bash
python camera_quality_cli.py photo.jpg
```

### Rank multiple images / cameras
```bash
python camera_quality_cli.py img1.jpg img2.jpg img3.jpg --rank
```

### Analyze an entire folder and export
```bash
python camera_quality_cli.py ./samples/ --rank --output ranking.csv
python camera_quality_cli.py ./samples/ --rank --output ranking.json
```

### Output as JSON to stdout
```bash
python camera_quality_cli.py ./samples/ --json
```

## Metrics

| Metric | Weight | Description |
|--------|--------|-------------|
| Sharpness | 35% | Image gradient magnitude – measures edge detail and focus quality |
| Contrast | 25% | Standard deviation of pixel luminance – measures tonal range |
| Color | 20% | RG/YB chrominance energy – measures color saturation and vibrancy |
| Exposure | 20% | Inverse of clipped pixel ratio – penalizes over/under-exposure |
| Noise | — | Inverse of local pixel variation – informational only |

**Overall score** = `Sharpness×0.35 + Contrast×0.25 + Color×0.20 + Exposure×0.20`

## Rating Scale

| Score | Rating |
|-------|--------|
| 90–100 | 🏆 EXCELLENT |
| 80–89 | 👍 VERY GOOD |
| 70–79 | ✅ GOOD |
| 60–69 | 🟡 FAIR |
| 50–59 | ⚠️ AVERAGE |
| 0–49 | 🔴 POOR |

## Requirements

- Python 3.8+
- Pillow
- NumPy

## Contributors

| Participant | Contribution |
|-------------|-------------|
| Mohammad Husain | Core metric algorithms, CLI architecture, EXIF parsing, ranking system, README |

## License

MIT

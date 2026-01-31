# OTDR to D365 Direct Integration

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Automated fiber optic testing workflow that reads OTDR `.sor` files and fills D365 Business Central testing lines directly - **no Excel needed!**

## 🚀 Features

- ✅ **Direct OTDR → ERP Integration** - Eliminates Excel middle step
- 🔐 **Automatic D365 Login** - No manual authentication needed
- 🎨 **Smart Color Detection** - Auto-detects fiber colors from filenames
- 📊 **Multiple Filling Modes** - Manual, Batch, or Auto confirmation
- 🔍 **Comprehensive Validation** - Checks for complete wavelength pairs
- 📈 **Detailed Statistics** - Processing summaries and fiber metrics
- ⚡ **50-70% Time Savings** - Streamlined workflow

## 📋 Table of Contents

- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
- [File Naming](#file-naming)
- [Features Explained](#features-explained)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## 🔧 Installation

### Prerequisites

- Python 3.8 or higher
- Google Chrome browser
- ChromeDriver (matching your Chrome version)
- Active internet connection

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/otdr-to-d365.git
cd otdr-to-d365
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

Or manually:

```bash
pip install selenium otdrparser
```

**If you encounter errors:**

```bash
pip install -r requirements.txt --break-system-packages
```

### Step 3: Download ChromeDriver

1. Check your Chrome version: `chrome://version`
2. Download matching ChromeDriver: https://chromedriver.chromium.org/downloads
3. Add to system PATH or place in project folder

## ⚡ Quick Start

### 1. Prepare Your Files

Organize your OTDR `.sor` files in a folder. Each fiber needs **both wavelengths**:

```
folder/
  ├── BK-fiber1_1310.sor
  ├── BK-fiber1_1550.sor
  ├── OR-fiber2_1310.sor
  ├── OR-fiber2_1550.sor
  └── ...
```

### 2. Run the Script

```bash
python otdr_to_d365_direct.py
```

### 3. Follow the Prompts

1. Select folder with `.sor` files
2. Review OTDR processing results
3. Choose filling mode (Batch recommended)
4. Browser opens and logs in automatically
5. Navigate to Bare Fibre Testing in D365
6. Click in first empty row
7. Press ENTER to fill data

### 4. Save in D365

**Important:** Don't forget to save the record in D365!

## 📖 Usage

### Complete Workflow

```
┌─────────────────┐
│  .sor Files     │
│  (OTDR Data)    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Script Parses  │
│  & Validates    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Auto-Login to  │
│  D365 ERP       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Fill Testing   │
│  Lines Table    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Save Record    │
│  (Manual)       │
└─────────────────┘
```

### Filling Modes

#### 1. Manual Mode
- Confirms each line individually
- Shows full fiber details
- Best for: First-time use, critical testing

#### 2. Batch Mode ⭐ **Recommended**
- Confirms groups of lines (10, 20, 50, etc.)
- Shows batch preview
- Best for: Daily operations

#### 3. Auto Mode
- Fills all lines without confirmation
- Maximum speed
- Best for: Routine testing with verified data

## 📝 File Naming

### Required Format

Filenames **must** contain wavelength indicators:
- `1310` for 1310nm measurements
- `1550` for 1550nm measurements

### Color Detection (Optional)

Include color codes in filenames for automatic detection:

| Code | Color  | Code | Color  |
|------|--------|------|--------|
| BL   | Blue   | RD   | Red    |
| OR   | Orange | BK   | Black  |
| GR   | Green  | YE   | Yellow |
| BR   | Brown  | VL   | Violet |
| SL   | Slate  | PK   | Rose   |
| WH   | White  | AQ   | Aqua   |

### Examples

✅ **Good:**
```
BK-0282118DH05-3_1310.sor  ← Color + ID + Wavelength
BK-0282118DH05-3_1550.sor
OR-0282077DH05-4_1310.sor
OR-0282077DH05-4_1550.sor
```

⚠️ **Acceptable:**
```
fiber001_1310.sor  ← No color (uses default order)
fiber001_1550.sor
```

❌ **Bad:**
```
fiber1.sor         ← Missing wavelength
test_1310.sor      ← No matching 1550
```

## 🎯 Features Explained

### Automatic Color Detection

The script detects fiber colors from filename prefixes:
- `BK-filename_1310.sor` → Detected as **Black**
- `OR-filename_1550.sor` → Detected as **Orange**

**Fallback:** If no color detected, uses standard 12-fiber order:
1. Blue, 2. Orange, 3. Green, 4. Brown, 5. Slate, 6. White,
7. Red, 8. Black, 9. Yellow, 10. Violet, 11. Rose, 12. Aqua

### Automatic Login

Credentials are stored in the script for convenience:

```python
# Default credentials (line ~770)
d365_username = "QC"
d365_password = "Qcagkenstm@7"
```

**To change:** Edit these variables in `otdr_to_d365_direct.py`

### Data Validation

The script validates:
- ✅ Each fiber has both 1310nm and 1550nm files
- ✅ Files contain valid OTDR data
- ✅ Attenuation values are extracted successfully
- ✅ Fiber lengths are calculated

**Incomplete pairs** are reported but skipped during processing.

### Statistics Output

After processing, you'll see:

```
SUMMARY STATISTICS
═══════════════════════════════════════════
✓ Total .sor files processed: 48
✓ Complete fiber pairs: 24
✓ Lines filled in D365: 24
✓ Average fiber length: 4247.50 meters
✓ Length range: 4100 - 4380 meters
```

## 🔍 Troubleshooting

### Common Issues

#### "otdrparser not installed"

```bash
pip install otdrparser --break-system-packages
```

#### "No complete fiber pairs found"

**Cause:** Missing wavelength files

**Solution:** Ensure each fiber has both 1310nm and 1550nm:
- ✅ `fiber_1310.sor` + `fiber_1550.sor`
- ❌ Only `fiber_1310.sor`

#### "ChromeDriver not found"

1. Download from: https://chromedriver.chromium.org/
2. Match your Chrome version
3. Add to PATH or place in project folder

#### Auto-login fails

- Verify internet connection
- Check if D365 website is accessible
- Manually log in if needed
- Update credentials if password changed

#### Script fills wrong cells

- Click in **FIRST EMPTY ROW** of Spool ID column
- Ensure Testing Lines table is visible
- Don't click away during filling

### Debug Mode

For detailed output, check console messages:
- File detection results
- Wavelength pairing status
- Color detection results
- Processing errors

## 📊 Data Filled in D365

| Column | Source | Example |
|--------|--------|---------|
| Spool ID | Filename (cleaned) | 0282118DH05-3 |
| Fiber ID | Auto from color | 8 (Black) |
| Fiber Color | Detected/default | Black |
| 1310nm | OTDR attenuation | 0.352 |
| 1550nm | OTDR attenuation | 0.248 |
| Fiber Length | OTDR calculation | 4250 |
| Remarks | Auto-filled | OK |

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improvement`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/improvement`)
5. Open a Pull Request

### Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR-USERNAME/otdr-to-d365.git
cd otdr-to-d365

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built for fiber optic quality control testing
- Integrates with D365 Business Central ERP
- Uses [otdrparser](https://pypi.org/project/otdrparser/) for OTDR file parsing

## 📞 Support

For issues and questions:
- Open an issue on GitHub
- Check the [QUICK_START.md](QUICK_START.md) guide
- Review [README.md](README.md) for detailed documentation

## 🔄 Version History

### v1.0.0 (Current)
- Initial release
- OTDR to D365 direct integration
- Automatic login functionality
- Color detection from filenames
- Batch/Manual/Auto filling modes
- Comprehensive validation and statistics

---

**Made with ❤️ for efficient fiber testing workflows**

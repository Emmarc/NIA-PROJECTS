# D365 Unified Auto-Fill System

## Overview
A unified Python application that automates data entry for all fiber optic test stations in D365 Business Central.

## Supported Test Stations

1. **Bare Fiber Testing** - Bare Fibre Testing Lines
2. **Secondary Tubing QC** - TUBE TEST RESULTS  
3. **SZ Stranding** - Fiber Details
4. **Sheathing Production** - OTDR / Fiber Lines

## Architecture

### Core Components

```
D365UnifiedAutoFill (Main App)
├── ExcelReader (Data Input)
│   ├── select_file()
│   ├── select_sheet()
│   └── read_data()
├── D365Navigator (Browser Control)
│   ├── start_browser()
│   ├── navigate_to_erp()
│   └── wait_for_user()
├── DataEntryEngine (Form Filling)
│   └── fill_record()
└── UserInterface (User Interaction)
    ├── select_station()
    ├── select_mode()
    └── select_batch_size()
```

### Key Features

✅ **Unified Configuration System**
- Single configuration per station
- Centralized column mappings
- Reusable logic across all stations

✅ **Smart Excel Reading**
- Automatic sheet detection
- Configurable row ranges
- Data validation and cleaning

✅ **3 Filling Modes**
- **Manual**: Confirm each record individually
- **Batch**: Confirm groups of records (recommended)
- **Auto**: No confirmation, fill all

✅ **Robust Error Handling**
- Graceful failures
- Continue on errors
- Detailed progress tracking

## Configuration Structure

Each station has a `StationConfig` with:

```python
StationConfig(
    name="Display Name",
    table_name="ERP Table Name",
    field_order=[...],              # ERP field names
    uses_fiber_id_mapping=True/False,  # Auto color-to-ID
    excel_row_start=10,             # 0-indexed row
    excel_row_end=45,               # None = read until empty
    excel_columns={                 # field: (index, letter)
        'spool_id': (1, 'B'),
        'fiber_color': (3, 'D'),
        ...
    },
    tab_sequence=[...]              # TAB navigation order
)
```

## Excel File Requirements

### Bare Fiber Testing
- **Rows**: 11-46 (Excel rows, data rows 10-45 0-indexed)
- **Columns**: B=Spool ID, D=Color, E=1310nm, F=1550nm, G=Length, H=Remarks
- **Auto-mapping**: Color → Fiber ID

### Secondary Tubing
- **Rows**: Starting row 14, read until empty
- **Columns**: A=S.NO, B=Color, D=1310nm, E=1550nm, F=Length, G=Remarks, H=Pass
- **Auto-mapping**: Color → Fiber ID

### SZ Stranding
- **Rows**: Starting row 14, read until empty
- **Columns**: A=Fiber No, B=Color, C=1310nm, D=1550nm, E=Length, F=Remarks
- **No fiber ID mapping**

### Sheathing
- **Rows**: Starting row 14, read until empty
- **Columns**: A=No, B=Color, C=1310nm, D=1550nm, E=Length, F=Remarks
- **No fiber ID mapping**

## Usage

### Option 1: Auto-Fill D365
```bash
python d365_unified_autofill.py
# Choose: 1. Fill D365 Test Station
# Select: Station type (1-4)
# Browse: Excel file
# Select: Mode (Manual/Batch/Auto)
# Browser opens → Navigate to D365 → Position cursor → Press ENTER
```

### Option 2: Test Excel Reading
```bash
python d365_unified_autofill.py
# Choose: 2. Test Excel File
# Select: Station type
# Browse: Excel file
# View: Parsed data without browser
```

## Workflow

1. **Select Test Station**
   - Choose from 4 available stations
   
2. **Select Excel File**
   - Paste path or browse
   - Auto-detects sheets
   
3. **Read & Validate Data**
   - Extracts records based on station config
   - Shows preview
   
4. **Choose Filling Mode**
   - Manual: Confirm each
   - Batch: Confirm groups (recommended)
   - Auto: No confirmation
   
5. **Browser Automation**
   - Opens Chrome
   - Navigates to D365
   - Waits for manual login/navigation
   - Fills data using TAB navigation
   
6. **Progress Tracking**
   - Real-time status
   - Error handling
   - Completion summary

## Color-to-Fiber ID Mapping

Used by Bare Fiber & Secondary Tubing:

```python
BLUE → 1      SLATE → 5     YELLOW → 9
ORANGE → 2    WHITE → 6     VIOLET → 10
GREEN → 3     RED → 7       PINK → 11
BROWN → 4     BLACK → 8     AQUA → 12
```

Variations: GRAY/GREY → 5, PURPLE → 10, CYAN → 12

## TAB Navigation Sequences

### Bare Fiber
1. Spool ID → 2. [Skip Fiber ID] → 3. Color → 4. 1310nm → 5. 1550nm → 6. Length → [ENTER]

### Secondary Tubing
1. [Skip S.NO] → 2. Color → 3. [Skip Fiber ID] → 4. 1310nm → 5. 1550nm → 6. Length → [ENTER]

### SZ Stranding
1. [Skip Fiber No] → 2. Color → 3. 1310nm → 4. 1550nm → 5. Length → [ENTER]

### Sheathing
1. [Skip No] → 2. Color → 3. 1310nm → 4. 1550nm → 5. Length → [ENTER]

## Error Handling

- **Excel Errors**: Validation messages, empty data checks
- **Browser Errors**: Graceful failures, continue on errors
- **User Cancellation**: Ctrl+C support, safe cleanup
- **Network Issues**: DNS-over-HTTPS for reliability

## Adding New Stations

1. Add enum to `TestStation`
2. Create `StationConfig` in `STATION_CONFIGS`
3. Define:
   - Field order (ERP column names)
   - Excel columns (mappings)
   - TAB sequence (navigation order)
   - Row ranges
   - Special handling (fiber ID mapping, etc.)

Example:
```python
TestStation.NEW_STATION: StationConfig(
    name="New Station Name",
    table_name="ERP Table Name",
    field_order=['Field1', 'Field2', ...],
    uses_fiber_id_mapping=False,
    excel_row_start=13,
    excel_row_end=None,
    excel_columns={
        'field1': (0, 'A'),
        'field2': (1, 'B'),
    },
    tab_sequence=['field1', 'field2']
)
```

## Dependencies

```bash
pip install pandas openpyxl selenium
```

Chrome WebDriver required (auto-managed by Selenium 4+)

## Tips

✅ **Use Batch Mode** for large datasets (10-50 records per batch)
✅ **Test Excel First** before filling D365 (Option 2)
✅ **Position cursor carefully** in the FIRST EMPTY cell
✅ **Don't forget to SAVE** in D365 after filling

## Troubleshooting

**Issue**: Browser can't reach ERP
- Solution: DNS-over-HTTPS is enabled automatically

**Issue**: Wrong columns filled
- Check TAB sequence in config
- Verify cursor position before start

**Issue**: Empty data
- Check Excel row/column configuration
- Use Test Mode to debug

**Issue**: Errors during filling
- Script continues automatically
- Review errors at end
- Retry failed records manually

## File Structure

```
d365_unified_autofill.py    # Main application
README.md                    # This file
```

## Version History

**v2.0** - Unified System
- Single codebase for all stations
- Improved architecture
- Better error handling
- Batch processing

**v1.x** - Individual Scripts
- Separate files per station
- Basic functionality

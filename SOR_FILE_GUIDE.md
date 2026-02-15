# D365 Unified Auto-Fill v3.0 - .SOR File Support

## 🎯 What's New in v3.0

### Primary Feature: .SOR File Reading
The system now **reads OTDR trace files directly** (.sor format) as the primary data source, with Excel as a backup.

### Why .SOR Files?
- **Direct from OTDR** - No manual Excel entry needed
- **More accurate** - Eliminates transcription errors
- **Faster workflow** - Skip the Excel step entirely
- **Automated extraction** - Pulls 1310nm, 1550nm, and length automatically

## 📦 Requirements

### Install otdrparser
```bash
pip install otdrparser
```

Without this library, the script falls back to Excel-only mode.

## 🔄 Workflow Comparison

### OLD Workflow (Excel Only):
```
OTDR Machine → Manual Excel Entry → D365 Script → D365 ERP
   ↓               ↓                    ↓
  .sor        Copy/paste          Auto-fill
  files        values              forms
```

### NEW Workflow (Direct .SOR):
```
OTDR Machine → D365 Script → D365 ERP
   ↓               ↓              ↓
  .sor         Read .sor      Auto-fill
  files         directly         forms
```

**Eliminates**: Manual Excel data entry step!

## 📂 File Organization

### .SOR File Naming Convention

The script expects .sor files named with this pattern:
```
{fiber_id}_{wavelength}.sor
```

**Examples:**
```
FJG04BBND0E_1310.sor
FJG04BBND0E_1550.sor

fiber01_1310nm.sor
fiber01_1550nm.sor

spool123_1310_nm.sor
spool123_1550_nm.sor
```

**Key Requirements:**
- Fiber ID comes first (before underscore)
- Wavelength must contain "1310" or "1550"
- Must have .sor extension
- Each fiber needs TWO files (one for each wavelength)

### Folder Structure

```
/OTDR_Tests/
  ├── FJG04BBND0E_1310.sor
  ├── FJG04BBND0E_1550.sor
  ├── FJGOBJHRA51_1310.sor
  ├── FJGOBJHRA51_1550.sor
  ├── FJEAAEHU04D_1310.sor
  ├── FJEAAEHU04D_1550.sor
  └── ...
```

## 🚀 Usage

### Option 1: Use .SOR Files (Recommended)

```bash
python d365_unified_autofill_with_sor.py
# Choose: 1 (Fill D365)
# Select: Station type
# Select: 1 (.SOR files)
# Browse: Folder with .sor files
# Select: Mode (Manual/Batch/Auto)
# Browser opens → Navigate D365 → Fill data
```

### Option 2: Fallback to Excel

```bash
python d365_unified_autofill_with_sor.py
# Choose: 1 (Fill D365)
# Select: Station type
# Select: 2 (Excel file)
# Browse: Excel file
# Select: Mode (Manual/Batch/Auto)
# Browser opens → Navigate D365 → Fill data
```

### Option 3: Test Data Reading

```bash
python d365_unified_autofill_with_sor.py
# Choose: 2 (Test mode)
# Select: Station type
# Select: Data source (.SOR or Excel)
# View: Parsed data without opening browser
```

## 📊 What Gets Extracted from .SOR Files

### From Each Fiber Pair (.sor files):

**1310nm file extracts:**
- 1310nm attenuation (dB/km)

**1550nm file extracts:**
- 1550nm attenuation (dB/km)
- **Fiber length** (meters) - ALWAYS from 1550nm measurement

### Data Format

The script converts .sor data into this format:
```python
{
    'spool_id': 'FJG04BBND0E',
    '1310nm': '0.307',
    '1550nm': '0.182',
    'length': '50405',
    'fiber_id': '10'  # If color mapping enabled
}
```

## 🔧 Technical Details

### SOR File Parsing

1. **Uses otdrparser library** to read binary .sor files
2. **Extracts KeyEvents block** containing fiber measurements
3. **Calculates attenuation** from slope data (loss per km)
4. **Calculates length** from death and fiber end positions
5. **Groups paired files** by fiber ID automatically

### Calculation Methods

**Attenuation (dB/km):**
```python
slope = fiber_event['slope']
loss_per_km = slope * 1000
attenuation = f"{loss_per_km:.3f}"
```

**Length (meters):**
```python
death_position = death_event['distance']
fiber_position = fiber_event['distance']
length_meters = floor(fiber_position - death_position)
```

### File Grouping Logic

```python
# From filename: "FJG04BBND0E_1310.sor"
fiber_id = "FJG04BBND0E"
wavelength = "1310"

# Groups into:
traces = {
    'FJG04BBND0E': {
        '1310': 'FJG04BBND0E_1310.sor',
        '1550': 'FJG04BBND0E_1550.sor'
    }
}
```

## ⚠️ Common Issues & Solutions

### Issue: "otdrparser not available"
**Cause:** Library not installed
**Solution:**
```bash
pip install otdrparser
```

### Issue: "No .sor files found"
**Cause:** Wrong folder selected or files not named correctly
**Solution:** 
- Check folder contains .sor files
- Verify naming: `{fiberid}_{wavelength}.sor`
- Check extensions are `.sor` not `.SOR` (case matters on Linux)

### Issue: "Could not determine wavelength"
**Cause:** Filename doesn't contain "1310" or "1550"
**Solution:** Rename files to include wavelength:
```
OLD: fiber01_a.sor → NEW: fiber01_1310.sor
OLD: fiber01_b.sor → NEW: fiber01_1550.sor
```

### Issue: "No paired files for fiber"
**Cause:** Missing one wavelength file
**Solution:** Each fiber needs BOTH 1310nm and 1550nm files

### Issue: "Not enough events in .sor file"
**Cause:** Corrupted or incomplete OTDR measurement
**Solution:** 
- Re-run OTDR test
- Use Excel mode as fallback for this fiber

### Issue: Extracted data looks wrong
**Cause:** Non-standard .sor format
**Solution:**
- Use Test Mode (option 2) to preview extracted data
- Compare with manual Excel entry
- Report issue with .sor file sample

## 📋 Filename Examples

### ✅ GOOD Filenames

```
FJG04BBND0E_1310.sor          # Clear fiber ID and wavelength
FJG04BBND0E_1550.sor

fiber01_1310nm.sor            # Simple numbering
fiber01_1550nm.sor

spool_123_1310_nm.sor         # With separators
spool_123_1550_nm.sor

TUBE01-FIBER05_1310.sor       # Complex IDs work too
TUBE01-FIBER05_1550.sor
```

### ❌ BAD Filenames

```
FJG04BBND0E.sor               # Missing wavelength
test_a.sor                    # Unclear which wavelength
fiber01.SOR                   # Missing wavelength
1310_fiber01.sor              # Wavelength should be after ID
fiber01_13.sor                # Incomplete wavelength
```

## 🔄 Migration Guide

### From Excel-Only to .SOR Mode

**Step 1:** Organize your .sor files
```bash
# Create folder structure
mkdir OTDR_Tests_2024_Feb

# Copy .sor files from OTDR
cp /path/to/otdr/traces/*.sor OTDR_Tests_2024_Feb/

# Verify naming
ls OTDR_Tests_2024_Feb/
```

**Step 2:** Test data extraction
```bash
python d365_unified_autofill_with_sor.py
# Choose: 2 (Test mode)
# Select station type
# Select: 1 (.SOR files)
# Browse to folder
# Verify extracted data looks correct
```

**Step 3:** Run D365 fill
```bash
python d365_unified_autofill_with_sor.py
# Choose: 1 (Fill D365)
# Continue as normal
```

### Keep Excel as Backup

You can still use Excel mode if:
- .sor files are incomplete
- OTDR data needs manual correction
- Specific fiber failed and was re-tested
- Working with old data without .sor files

## 🎯 Best Practices

### ✅ DO:
- Keep .sor files organized in dated folders
- Use consistent naming conventions
- Test data extraction before filling D365
- Keep Excel backup for critical tests
- Archive .sor files after use

### ❌ DON'T:
- Mix different test batches in same folder
- Rename files after extraction (breaks traceability)
- Delete .sor files immediately after use
- Use special characters in filenames
- Process very large batches (>100 fibers) in one go

## 📈 Performance Benefits

### Time Savings

**Excel Mode:**
- Export from OTDR: 2-5 min
- Manual Excel entry: 10-30 min per 10 fibers
- Run script: 2-5 min
- **Total: 14-40 min**

**.SOR Mode:**
- Export from OTDR: 2-5 min
- Run script: 2-5 min
- **Total: 4-10 min**

**Savings: 70-75% time reduction!**

### Accuracy Improvement

**Excel Mode:**
- Manual entry errors: 2-5% typical
- Decimal point errors common
- Copy/paste mistakes

**.SOR Mode:**
- Direct machine reading: 0% entry errors
- Automated extraction
- Consistent calculations

## 🔍 Troubleshooting

### Debug Mode

To see what the script is extracting:

```bash
python d365_unified_autofill_with_sor.py
# Choose: 2 (Test mode)
# Select: .SOR files
# Select folder
# Type 'y' to show all records
# Verify data looks correct
```

### Common Data Issues

**Length appears too short:**
- Check 1550nm file is present
- Length is ALWAYS from 1550nm measurement
- Verify death and fiber end events in .sor

**Attenuation seems high:**
- Check slope calculation in .sor file
- Compare with OTDR display value
- May indicate actual fiber issue

**Missing records:**
- Check both 1310nm and 1550nm files exist
- Verify filename follows pattern
- Check file isn't corrupted

## 📚 Reference

### Supported Station Types

All 4 stations support .sor mode:
1. ✅ Bare Fiber Testing
2. ✅ Secondary Tubing QC
3. ✅ SZ Stranding Line
4. ✅ Sheathing Production

### Required File Pairs

Each fiber needs:
- 1x .sor file with "1310" in name
- 1x .sor file with "1550" in name
- Both files must share same fiber ID prefix

### Extracted Fields

Depends on station type:
- **All stations:** 1310nm, 1550nm, length
- **Bare Fiber & Tubing:** fiber_id (auto-mapped from color if available)
- **SZ & Sheathing:** fiber_no or spool_id from filename

## 🆘 Support

If .SOR mode doesn't work:
1. Run Test Mode first
2. Check filename patterns
3. Verify otdrparser installed
4. Try Excel mode as fallback
5. Save .sor file samples for debugging

## 🎓 Advanced Usage

### Batch Processing Multiple Folders

```bash
# Process multiple test batches
for folder in Test_Batch_*; do
    python d365_unified_autofill_with_sor.py
    # Select folder: $folder
    # Process normally
done
```

### Custom Filename Patterns

If your .sor files use different naming:
1. Edit `SORParser.group_sor_files()` function
2. Modify regex pattern for your format
3. Test with Test Mode before production use

## 📝 Summary

**v3.0 adds .SOR file reading to provide:**
- ⚡ Faster workflow (skip Excel entry)
- ✅ Higher accuracy (no manual errors)
- 🔄 Automated extraction (less work)
- 💾 Backup mode (Excel still works)

**The best of both worlds: automation + flexibility!**

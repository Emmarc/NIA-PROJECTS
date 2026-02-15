# Quick Reference Guide

## Station Configurations at a Glance

### 1. Bare Fiber Testing
```
ERP Table: "Bare Fibre Testing Lines"
Excel Rows: 11-46 (data at rows 10-45, 0-indexed)
Excel Columns:
  B (1) = Spool ID
  D (3) = Fiber Color
  E (4) = 1310nm (dB/km)
  F (5) = 1550nm (dB/km)
  G (6) = Length (m)
  H (7) = Remarks

Tab Sequence:
  Spool ID → [Skip] → Color → 1310nm → 1550nm → Length → ENTER

Features:
  ✓ Auto Fiber ID from color
  ✓ Spool ID prefix removal (e.g., "AQ-123" → "123")
  ✓ Fixed row range (rows 11-46)
```

### 2. Secondary Tubing QC
```
ERP Table: "TUBE TEST RESULTS"
Excel Rows: 14+ (read until empty)
Excel Columns:
  A (0) = S.NO
  B (1) = COLOR
  D (3) = 1310nm (dB/Km)
  E (4) = 1550nm (dB/Km)
  F (5) = Length
  G (6) = Remarks
  H (7) = Pass

Tab Sequence:
  [Skip S.NO] → Color → [Skip Fiber ID] → 1310nm → 1550nm → Length → ENTER

Features:
  ✓ Auto Fiber ID from color
  ✓ Dynamic row count
  ✓ Pass/Fail field
```

### 3. SZ Stranding Line
```
ERP Table: "Fiber Details"
Excel Rows: 14+ (read until empty)
Excel Columns:
  A (0) = Fiber No.
  B (1) = Fiber Color
  C (2) = OTDR 1310 (dB/km)
  D (3) = OTDR 1550 (dB/km)
  E (4) = Length (Meters)
  F (5) = Remarks

Tab Sequence:
  [Skip Fiber No] → Color → 1310nm → 1550nm → Length → ENTER

Features:
  ✗ No auto Fiber ID
  ✓ Dynamic row count
  ✓ Simplified fields
```

### 4. Sheathing Production
```
ERP Table: "OTDR / Fiber Lines"
Excel Rows: 14+ (read until empty)
Excel Columns:
  A (0) = No.
  B (1) = FIBER COLOR
  C (2) = 1310nm (dB/km)
  D (3) = 1550nm (dB/km)
  E (4) = Length (M)
  F (5) = Remarks

Tab Sequence:
  [Skip No] → Color → 1310nm → 1550nm → Length → ENTER

Features:
  ✗ No auto Fiber ID
  ✓ Dynamic row count
  ✓ Simplified fields
```

## Command Quick Reference

### Run Auto-Fill
```bash
python d365_unified_autofill.py
# Choose: 1
```

### Test Excel Only
```bash
python d365_unified_autofill.py
# Choose: 2
```

## Excel File Naming Conventions

### Recommended Sheet Names
- **Bare Fiber**: "21Jan2026", "15Feb2026", etc.
- **Secondary Tubing**: "TUBE-TEST-2026-02-15"
- **SZ Stranding**: "SZQC-24F", "SZQC-48F", etc.
- **Sheathing**: "SHQC-001", "SHQC-002", etc.

### Example File Structures

**Bare Fiber Excel:**
```
Row  | A  | B           | C    | D      | E       | F       | G        | H
-----|----+-------------+------+--------+---------+---------+----------+----------
8    |    | G652D       |      | OTDR-3 |         |         |          |
9    |    |             |      |        |         |         |          |
10   |    | Spool ID    |      | Color  | 1310nm  | 1550nm  | Length   | Remarks
11   |    | PI-FJG04... |      | VIOLET | 0.307   | 0.182   | 50405.00 |
12   |    | PI-FJGOBJ...|      | VIOLET | 0.302   | 0.179   | 50517.00 |
...
```

**SZ Stranding Excel:**
```
Row  | A         | B       | C         | D         | E       | F
-----|-----------|---------|-----------|-----------|---------|----------
13   | Fiber No. | Color   | 1310      | 1550      | Length  | Remarks
14   | 1         | Blue    | 0.316     | 0.185     | 6276    |
15   | 2         | Orange  | 0.311     | 0.182     | 6273    |
...
```

## Batch Size Recommendations

### By Record Count
- **< 20 records**: Manual mode or small batches (5-10)
- **20-50 records**: Batch mode (10-20 per batch)
- **50-100 records**: Batch mode (20-50 per batch)
- **> 100 records**: Auto mode or large batches (50+)

### By Station Type
- **Bare Fiber**: 10-20 per batch (typical: 36 lines)
- **Secondary Tubing**: 12-24 per batch (ribbon-based)
- **SZ Stranding**: 24-48 per batch (standard counts)
- **Sheathing**: 24-48 per batch (standard counts)

## Keyboard Shortcuts During Filling

- **ENTER**: Confirm and proceed
- **skip** or **s**: Skip current record/batch
- **stop**: Stop filling process
- **Ctrl+C**: Emergency stop (anytime)

## Common Scenarios

### Scenario 1: Filling a New Bare Fiber Test
```
1. Run script → Choose option 1
2. Select: 1 (Bare Fiber)
3. Browse to Excel file
4. Select sheet (e.g., "15Feb2026")
5. Choose: 2 (Batch mode)
6. Enter batch size: 10
7. Browser opens → Login to D365
8. Navigate: Bare Fibre Testing → Open record
9. Click: First empty cell in Spool ID column
10. Press ENTER → Confirm batches → Done!
```

### Scenario 2: Testing Excel Before Running
```
1. Run script → Choose option 2
2. Select station type
3. Browse to Excel file
4. Review data preview
5. Check for errors
6. Type 'y' to see all records
7. Exit and fix any issues
```

### Scenario 3: Filling Multiple Files
```
Same session workflow:
1. Fill first file (complete process)
2. In D365: Navigate to next record
3. Script prompts: "Process another file? (y/n)"
4. Type 'y' → Select next Excel file
5. Repeat until done
```

## Error Messages & Solutions

### "No data found in Excel"
**Cause**: Row/column configuration mismatch
**Solution**: 
- Check Excel structure matches config
- Use Test Mode to debug
- Verify row_start and columns in config

### "Error filling record X"
**Cause**: Field mismatch or timing issue
**Solution**:
- Script continues automatically
- Note the record number
- Fill manually later
- Check TAB sequence config

### "No file selected"
**Cause**: File browser cancelled
**Solution**: Re-run and select file

### "Sheet not found"
**Cause**: Excel file structure
**Solution**: Use sheet selection option

## Performance Tips

✅ **Use Batch Mode** - Faster than manual, safer than auto
✅ **Optimal Batch Sizes** - 10-50 records depending on data
✅ **Test First** - Always run Test Mode on new Excel formats
✅ **Clean Data** - Remove extra rows/columns in Excel
✅ **Stable Connection** - Ensure good internet for ERP access

## Customization Examples

### Adding a New Field
```python
# In StationConfig
excel_columns={
    'new_field': (8, 'I'),  # Column I, index 8
    ...
}

# In tab_sequence
tab_sequence=['...', 'new_field', '...']
```

### Changing Row Range
```python
excel_row_start=15,  # Start at row 16 (0-indexed)
excel_row_end=50,    # End at row 50, or None for dynamic
```

### Adding Custom Validation
```python
# In ExcelReader.read_data(), after record creation:
if not record.get('1310nm') or float(record['1310nm']) > 1.0:
    print(f"  ⚠ Warning: Invalid 1310nm value at row {i}")
    continue
```

## File Locations

### Default Paths
```
Working Directory: /home/claude/
Script: d365_unified_autofill.py
Docs: README.md, QUICK_REFERENCE.md
```

### Excel File Locations (Examples)
```
Windows: C:\Users\YourName\Documents\Fiber Tests\
Linux: ~/Documents/FiberTests/
Network: \\server\FiberTests\
```

## Browser Requirements

- **Chrome**: Latest version recommended
- **ChromeDriver**: Auto-managed by Selenium 4+
- **Resolution**: 1920x1080+ for best visibility
- **Connection**: Stable internet for ERP access

## Best Practices

1. **Always test Excel first** before filling D365
2. **Use descriptive sheet names** (dates, IDs)
3. **Keep Excel files organized** by station type
4. **Batch size = comfort level** (not too big, not too small)
5. **Position cursor carefully** before starting
6. **Don't multitask** during auto-fill
7. **Save frequently** in D365
8. **Keep script window visible** for progress
9. **Review filled data** after completion
10. **Backup Excel files** before modifications

## Support Checklist

When reporting issues, provide:
- [ ] Station type used
- [ ] Excel file structure (rows/columns)
- [ ] Error message (full text)
- [ ] Record number where error occurred
- [ ] Screenshot of Excel data
- [ ] Screenshot of D365 table
- [ ] Batch size and mode used

## Quick Troubleshooting

| Problem | Quick Fix |
|---------|-----------|
| Wrong columns filled | Check cursor position, verify TAB sequence |
| Skipped records | Check Excel data completeness |
| Browser won't open | Check Chrome installation |
| Can't reach ERP | Check internet connection |
| Data not showing | Press ENTER to move to next row |
| Script frozen | Press Ctrl+C, restart |
| Color not mapping | Check COLOR_TO_FIBER_ID dictionary |

## Version Check

Current Version: **2.0 - Unified System**

To check version:
```python
# Open d365_unified_autofill.py
# Check line 4 for version info
```

## Contact & Updates

For issues, improvements, or questions:
- Review README.md for detailed documentation
- Check QUICK_REFERENCE.md (this file) for quick answers
- Test Excel data with Test Mode before reporting issues

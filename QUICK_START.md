# Quick Start Guide - OTDR to D365 Direct

## ⚡ 5-Minute Setup

### 1. Install Dependencies (First Time Only)

```bash
pip install selenium otdrparser
```

If that doesn't work, try:
```bash
pip install selenium otdrparser --break-system-packages
```

### 2. Download ChromeDriver

- Go to: https://chromedriver.chromium.org/downloads
- Download version matching your Chrome browser
- Put `chromedriver.exe` in same folder as script OR add to PATH

### 3. Organize Your Files

Put all `.sor` files in one folder. Each fiber needs TWO files:
```
fiber-1_1310.sor  ← 1310nm wavelength
fiber-1_1550.sor  ← 1550nm wavelength
```

---

## 🚀 Running the Script

### Step-by-Step

1. **Run script:**
   ```bash
   python otdr_to_d365_direct.py
   ```

2. **Select folder:**
   - Paste path to folder with .sor files, OR
   - Press ENTER to browse

3. **Review results:**
   - Check how many complete pairs found
   - Review any errors or incomplete pairs

4. **Choose mode:**
   ```
   1 = Manual (confirm each line)
   2 = Batch (confirm groups) ← RECOMMENDED
   3 = Auto (no confirmation)
   ```

5. **Set batch size** (if batch mode):
   ```
   Recommended: 10, 12, or 24
   ```

6. **Open D365:**
   - Browser opens automatically
   - **Script logs in automatically** (Username: QC)
   - Wait for D365 to load
   - Go to Bare Fibre Testing
   - Open your test record (e.g., BFQC2600009)
   - Scroll to Testing Lines table
   - **IMPORTANT:** Click in FIRST EMPTY ROW, Spool ID column

7. **Fill data:**
   - Press ENTER to start
   - Confirm each batch
   - Watch progress

8. **Save in D365:**
   - ⚠️ **DON'T FORGET TO SAVE!**
   - Click Save button in D365

---

## ✅ Checklist Before Running

- [ ] All .sor files in one folder
- [ ] Each fiber has BOTH 1310nm AND 1550nm files
- [ ] Filenames include wavelength (1310 or 1550)
- [ ] Python installed
- [ ] selenium and otdrparser installed
- [ ] Chrome browser installed
- [ ] ChromeDriver downloaded
- [ ] D365 credentials configured (default: QC / Qcagkenstm@7)
- [ ] Internet connection active

---

## 🎯 File Naming Examples

### ✅ GOOD (will work perfectly)
```
BK-0282118DH05-3_1310.sor
BK-0282118DH05-3_1550.sor
OR-0282077DH05-4_1310.sor
OR-0282077DH05-4_1550.sor
```

### ⚠️ OK (will work, but uses default colors)
```
0282118DH05-3_1310.sor
0282118DH05-3_1550.sor
fiber_test_1310.sor
fiber_test_1550.sor
```

### ❌ BAD (will NOT work)
```
fiber1.sor          ← No wavelength!
test_1310.sor       ← No matching 1550!
data.sor            ← No wavelength!
```

---

## 🔧 Common Errors & Quick Fixes

### "otdrparser not installed"
```bash
pip install otdrparser --break-system-packages
```

### "No complete fiber pairs found"
- Check each fiber has BOTH 1310 and 1550 files
- Make sure filenames contain "1310" or "1550"

### "ChromeDriver not found"
- Download: https://chromedriver.chromium.org/
- Put in same folder as script

### Script fills wrong cells
- Make sure you clicked in FIRST EMPTY ROW
- Click in Spool ID column (first column)
- D365 table must be visible on screen

### Auto-login fails
- Check internet connection
- Verify D365 website is accessible
- Manually log in if auto-login doesn't work
- Check if password has changed
- Update credentials in script if needed

---

## 📊 What You'll See

### Console Output Example:
```
Found 24 .sor files
Complete pairs (both wavelengths): 12

Processing #1: BK-0282118DH05-3
  Color: Black (detected)
  ✓ Success - 1310: 0.352 dB/km, 1550: 0.248 dB/km

✓ Ready to fill 12 lines in D365
```

### D365 Output:
Each line filled with:
- Spool ID (from filename)
- Fiber ID (1-12, based on color)
- Color (detected or default)
- 1310nm attenuation
- 1550nm attenuation
- Fiber length (meters)
- Remarks (OK)

---

## 💡 Pro Tips

### For Daily Use
1. Keep all .sor files for one cable in one folder
2. Use batch mode with batch size = number of fibers
3. Always review the preview before confirming
4. Check statistics after completion

### For Troubleshooting
1. Start with manual mode first time
2. Test with 1-2 fibers before running full cable
3. Keep browser window visible during filling
4. Don't click away from D365 table while filling

### Time Savings
- Old way: ~5-10 minutes per cable
- New way: ~2-3 minutes per cable
- **Save 50-70% of time!**

---

## 🎬 First Run Walkthrough

**Scenario:** Testing a 12-fiber cable

1. Put 24 .sor files (12 fibers × 2 wavelengths) in `C:\OTDR\Cable_A`

2. Run script:
   ```bash
   python otdr_to_d365_direct.py
   ```

3. When prompted, paste: `C:\OTDR\Cable_A`

4. Script shows:
   ```
   Found 24 .sor files
   Complete pairs: 12
   Ready to fill 12 lines
   ```

5. Choose mode: `2` (batch)

6. Batch size: `12` (one batch for whole cable)

7. Browser opens → Log in to D365

8. Navigate to: Bare Fibre Testing → Open record BFQC2600009

9. Scroll to Testing Lines table

10. Click in first empty row, Spool ID column

11. Go back to script terminal, press ENTER

12. Script fills all 12 lines in one batch

13. **SAVE the D365 record!**

14. Done! ✅

---

## 🆘 Help

### If Script Crashes
1. Check error message
2. Verify all requirements installed
3. Make sure file pairs are complete
4. Try with smaller batch or manual mode

### If Data Looks Wrong
1. Check source .sor files are correct
2. Verify wavelengths in filenames
3. Review color detection in console
4. Use manual mode to inspect each line

### If Browser Issues
1. Update Chrome browser
2. Download matching ChromeDriver
3. Close all Chrome windows before running
4. Check D365 login works manually

---

## 📞 Still Stuck?

Check the full README.md for:
- Detailed troubleshooting
- Advanced configuration
- File naming standards
- Complete examples

---

**Ready to start? Run the script and follow the prompts! 🚀**

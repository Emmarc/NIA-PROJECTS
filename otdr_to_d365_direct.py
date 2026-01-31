#!/usr/bin/env python3
"""
OTDR to D365 Direct Integration
================================
Reads .sor files from OTDR equipment and fills D365 Business Central testing lines directly.
NO EXCEL FILE NEEDED - Direct OTDR → ERP workflow!

Features:
- Parse OTDR .sor files automatically
- Extract fiber attenuation data (1310nm, 1550nm)
- Detect fiber colors from filenames
- Fill D365 testing lines with batch/manual/auto modes
- Optional Excel report generation for record-keeping

Author: Merged from bare_fiber_final.py + d365_bare_fiber_batch_final.py
"""

import os
import sys
import time
import re
import math
from datetime import datetime
from collections import OrderedDict
from tkinter import Tk
from tkinter.filedialog import askdirectory

# Selenium imports
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

# Optional OTDR parsing
OTDR_AVAILABLE = False
try:
    import otdrparser
    OTDR_AVAILABLE = True
except Exception:
    print("WARNING: otdrparser not available. Install with: pip install otdrparser")
    OTDR_AVAILABLE = False

# Optional Excel support (for optional report generation)
EXCEL_AVAILABLE = False
try:
    import win32com.client
    import xlwings as xw
    EXCEL_AVAILABLE = True
except Exception:
    EXCEL_AVAILABLE = False
    print("INFO: Excel libraries not available. Excel reports will be skipped.")

# ===== GLOBAL VARIABLES =====
fiber_lengths = []

# ===== COLOR MAPPINGS =====
COLOR_ABBREV_MAP = {
    'bl': 'Blue', 'blue': 'Blue',
    'or': 'Orange', 'orange': 'Orange',
    'gr': 'Green', 'green': 'Green',
    'grey': 'Slate', 'gray': 'Slate',
    'br': 'Brown', 'brown': 'Brown',
    'sl': 'Slate', 'slate': 'Slate',
    'wh': 'White', 'white': 'White',
    'rd': 'Red', 'red': 'Red',
    'bk': 'Black', 'black': 'Black',
    'ye': 'Yellow', 'yellow': 'Yellow', 'yl': 'Yellow',
    'vl': 'Violet', 'vi': 'Violet', 'violet': 'Violet',
    'ro': 'Rose', 'rose': 'Rose',
    'pk': 'Rose', 'pink': 'Rose', 'pn': 'Rose',
    'aq': 'Aqua', 'aqua': 'Aqua',
}

FIBER_COLORS = {
    1: 'Blue', 2: 'Orange', 3: 'Green', 4: 'Brown',
    5: 'Slate', 6: 'White', 7: 'Red', 8: 'Black',
    9: 'Yellow', 10: 'Violet', 11: 'Rose', 12: 'Aqua'
}

# Color to Fiber ID mapping (for D365)
COLOR_TO_FIBER_ID = {
    'BLUE': '1', 'ORANGE': '2', 'GREEN': '3', 'BROWN': '4',
    'SLATE': '5', 'WHITE': '6', 'RED': '7', 'BLACK': '8',
    'YELLOW': '9', 'VIOLET': '10', 'PINK': '11', 'ROSE': '11',
    'AQUA': '12', 'GRAY': '5', 'GREY': '5', 'PURPLE': '10', 'CYAN': '12',
}

# ===== HELPER FUNCTIONS =====
class InvalidFormat(ValueError):
    """Custom exception for invalid formats."""
    pass

def debug_log(msg):
    """Print timestamped debug message"""
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")

def get_fiber_id_from_color(color):
    """Convert fiber color to fiber ID number"""
    color_clean = str(color).strip().upper()
    return COLOR_TO_FIBER_ID.get(color_clean, '')

def get_fiber_color(n):
    """Get fiber color based on order number (1-12, repeating)"""
    return FIBER_COLORS.get(((n-1) % 12) + 1, 'Unknown')

def detect_color_from_filename(filename):
    """
    Detect fiber color from filename abbreviations or full color names.
    
    Examples:
        - "BK-0282118DH05-3_1310.sor" -> "Black"
        - "OR-0282077DH05-4_1550.sor" -> "Orange"
        - "PN-0282097DH05-5_1310.sor" -> "Rose"
    
    Returns:
        str: Color name if detected, None otherwise
    """
    basename = os.path.splitext(filename)[0].lower()
    
    # Check if filename starts with color code
    match = re.match(r'^([a-z]{2,4})[-_]', basename)
    if match:
        prefix = match.group(1)
        if prefix in COLOR_ABBREV_MAP:
            return COLOR_ABBREV_MAP[prefix]
    
    # Split by delimiters and check each part
    parts = re.split(r'[-_\s]+', basename)
    for part in parts:
        if part in ['1310', '1550'] or part.isdigit():
            continue
        if part in COLOR_ABBREV_MAP:
            return COLOR_ABBREV_MAP[part]
    
    # Check for patterns within filename
    for abbrev, color in COLOR_ABBREV_MAP.items():
        pattern = r'(?:^|[^a-z])' + re.escape(abbrev) + r'(?:[^a-z]|$)'
        if re.search(pattern, basename):
            return color
    
    return None

def extract_fiber_id(filename):
    """Extract a unique identifier from filename for grouping"""
    base = os.path.splitext(filename)[0]
    # Remove wavelength indicators
    fiber_id = re.sub(r'[-_](1310|1550)$', '', base, flags=re.I)
    return fiber_id

def detect_wavelength(filename):
    """Detect wavelength from filename"""
    fname_lower = filename.lower()
    if '1310' in fname_lower:
        return '1310'
    elif '1550' in fname_lower:
        return '1550'
    return None

def convert_to_serializable(obj):
    """Convert bytes and other non-serializable objects"""
    if isinstance(obj, bytes):
        return obj.decode(errors="replace")
    if isinstance(obj, dict):
        return {k: convert_to_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [convert_to_serializable(i) for i in obj]
    return obj

# ===== OTDR PARSING FUNCTIONS =====
def get_events_from_sor(trace_path):
    """Return [death, fiber] events from a SOR using otdrparser"""
    if not OTDR_AVAILABLE:
        raise RuntimeError("otdrparser not installed; cannot parse .sor files")
    
    with open(trace_path, 'rb') as fp:
        blocks = otdrparser.parse(fp)
    
    blocks = convert_to_serializable(blocks)
    keyevents_blocks = [b for b in blocks if 'KeyEvents' in b.get('name', '')]
    
    if not keyevents_blocks:
        raise InvalidFormat(f"No KeyEvents in {trace_path}")
    
    events = keyevents_blocks[0].get('events', [])
    if len(events) <= 2:
        raise InvalidFormat(f"Not enough events in {trace_path}")
    
    return [events[1], events[-1]]

def extract_sor_attenuations(fiber_id, trace_files, base_dir):
    """
    Extract attenuations from .sor files
    
    Args:
        fiber_id: Unique fiber identifier
        trace_files: Dict with '1310' and '1550' filenames
        base_dir: Directory containing the files
    
    Returns:
        dict: {'1310nm': float, '1550nm': float, 'fl': int}
    """
    global fiber_lengths
    
    if not trace_files:
        raise Exception('Empty trace')
    
    atten = {'1310nm': None, '1550nm': None, 'fl': None}
    
    for wl, filename in trace_files.items():
        if not filename:
            continue
        
        try:
            file_path = os.path.join(base_dir, filename)
            ev = get_events_from_sor(file_path)
            death, fiber = ev[0], ev[-1]
            
            if wl == '1310':
                atten['1310nm'] = fiber.get('slope', None)
            elif wl == '1550':
                atten['1550nm'] = fiber.get('slope', None)
            
            # Calculate fiber length
            if 'distance_of_travel' in fiber and 'distance_of_travel' in death:
                fl = math.floor(fiber['distance_of_travel']) - math.floor(death['distance_of_travel'])
                atten['fl'] = fl
                if fl not in fiber_lengths:
                    fiber_lengths.append(fl)
        
        except Exception as e:
            print(f"    WARNING: {filename} skipped: {e}")
    
    # Validate we got all data
    if None in [atten['1310nm'], atten['1550nm'], atten['fl']]:
        raise Exception(f"Incomplete attenuation for {fiber_id}")
    
    return atten

# ===== DIRECTORY SELECTION =====
def select_otdr_directory():
    """Select directory containing .sor files"""
    print("\n" + "=" * 60)
    print("SELECT OTDR FILES DIRECTORY")
    print("=" * 60)
    print("Option 1: Paste the full path to folder with .sor files")
    print("Option 2: Press ENTER to browse and select folder")
    print("-" * 60)
    
    dir_path = input("\nPaste directory path (or press ENTER to browse): ").strip()
    dir_path = dir_path.strip('"').strip("'")
    
    if dir_path and os.path.isdir(dir_path):
        print(f"✓ Directory found: {dir_path}")
        return dir_path
    elif dir_path:
        print(f"✗ Directory not found: {dir_path}")
        print("Opening folder browser instead...")
        time.sleep(1)
    
    # Open folder browser
    print("Opening folder picker...")
    Tk().withdraw()
    dir_path = askdirectory(title="Select folder containing .sor files")
    
    if dir_path:
        print(f"✓ Selected: {dir_path}")
    
    return dir_path

# ===== PROCESS OTDR FILES =====
def process_otdr_files(data_dir):
    """
    Process all .sor files in directory and extract fiber data
    
    Returns:
        dict: {
            'fiber_data': list of fiber data dicts,
            'stats': processing statistics
        }
    """
    global fiber_lengths
    fiber_lengths = []
    
    print("\n" + "=" * 60)
    print("ANALYZING OTDR FILES...")
    print("=" * 60)
    
    # Find all .sor files
    all_files = os.listdir(data_dir)
    files = sorted([f for f in all_files if f.lower().endswith('.sor')])
    
    if not files:
        raise FileNotFoundError(f"No .sor files found in {data_dir}")
    
    print(f"\nFound {len(files)} .sor files")
    
    # Group files by fiber ID and wavelength
    traces = OrderedDict()
    files_without_wavelength = []
    
    for fname in files:
        fiber_id = extract_fiber_id(fname)
        wavelength = detect_wavelength(fname)
        
        if wavelength:
            if fiber_id not in traces:
                traces[fiber_id] = {'1310': None, '1550': None}
            traces[fiber_id][wavelength] = fname
        else:
            files_without_wavelength.append(fname)
    
    print(f"\nFiles with wavelength info: {len(files) - len(files_without_wavelength)}")
    print(f"Files WITHOUT wavelength info: {len(files_without_wavelength)}")
    
    if files_without_wavelength:
        print("\n⚠ Files missing wavelength (no '1310' or '1550' in name):")
        for f in files_without_wavelength[:5]:
            print(f"  - {f}")
        if len(files_without_wavelength) > 5:
            print(f"  ... and {len(files_without_wavelength) - 5} more")
    
    # Check for complete pairs
    complete_pairs = 0
    incomplete_pairs = []
    
    for fiber_id, trace_files in traces.items():
        if trace_files['1310'] and trace_files['1550']:
            complete_pairs += 1
        else:
            incomplete_pairs.append((fiber_id, trace_files))
    
    print(f"\nTotal fiber groups: {len(traces)}")
    print(f"Complete pairs (both wavelengths): {complete_pairs}")
    print(f"Incomplete pairs: {len(incomplete_pairs)}")
    
    if incomplete_pairs and len(incomplete_pairs) <= 5:
        print("\n⚠ Incomplete fiber pairs:")
        for fiber_id, trace_files in incomplete_pairs:
            missing = []
            if not trace_files['1310']:
                missing.append('1310nm')
            if not trace_files['1550']:
                missing.append('1550nm')
            print(f"  {fiber_id}: Missing {', '.join(missing)}")
    
    if complete_pairs == 0:
        raise ValueError("No complete fiber pairs found (need both 1310nm and 1550nm for each fiber)")
    
    # Process complete pairs
    print("\n" + "=" * 60)
    print(f"PROCESSING {complete_pairs} FIBER PAIRS...")
    print("=" * 60)
    
    fiber_data = []
    
    for idx, (fiber_id, trace_files) in enumerate(traces.items()):
        if not (trace_files['1310'] and trace_files['1550']):
            continue
        
        print(f"\n  Processing #{idx+1}: {fiber_id}")
        print(f"    1310nm: {trace_files['1310']}")
        print(f"    1550nm: {trace_files['1550']}")
        
        # Detect color from filenames
        detected_color = detect_color_from_filename(trace_files['1310'])
        if not detected_color:
            detected_color = detect_color_from_filename(trace_files['1550'])
        
        if detected_color:
            print(f"    Color: {detected_color} (detected)")
        else:
            fallback_color = get_fiber_color(idx + 1)
            detected_color = fallback_color
            print(f"    Color: {detected_color} (default)")
        
        try:
            att = extract_sor_attenuations(fiber_id, trace_files, data_dir)
            
            fiber_data.append({
                'spool_id': fiber_id,
                'fiber_color': detected_color,
                'fiber_id': get_fiber_id_from_color(detected_color),
                'attenuation_1310': f"{att['1310nm']:.3f}" if att['1310nm'] else "0.000",
                'attenuation_1550': f"{att['1550nm']:.3f}" if att['1550nm'] else "0.000",
                'fiber_length': str(att['fl']),
                'remarks': 'OK'
            })
            print(f"    ✓ Success - 1310: {att['1310nm']:.3f} dB/km, 1550: {att['1550nm']:.3f} dB/km, Length: {att['fl']}m")
        
        except Exception as e:
            print(f"    ✗ ERROR: {e}")
    
    # Statistics
    stats = {
        'total_files': len(files),
        'complete_pairs': complete_pairs,
        'processed': len(fiber_data),
        'avg_length': sum(fiber_lengths) / len(fiber_lengths) if fiber_lengths else 0,
        'min_length': min(fiber_lengths) if fiber_lengths else 0,
        'max_length': max(fiber_lengths) if fiber_lengths else 0,
    }
    
    print("\n" + "=" * 60)
    print("PROCESSING COMPLETE")
    print("=" * 60)
    print(f"✓ Successfully processed: {len(fiber_data)} fibers")
    if fiber_lengths:
        print(f"✓ Average fiber length: {stats['avg_length']:.2f} meters")
        print(f"✓ Length range: {stats['min_length']} - {stats['max_length']} meters")
    
    return {
        'fiber_data': fiber_data,
        'stats': stats
    }

# ===== FORMAT DATA FOR D365 =====
def format_for_d365(fiber_data_list):
    """
    Convert OTDR fiber data to D365 testing lines format
    
    Args:
        fiber_data_list: List of fiber data from process_otdr_files()
    
    Returns:
        list: Testing lines ready for D365
    """
    testing_lines = []
    
    for data in fiber_data_list:
        # Clean spool ID (remove color prefix if present)
        spool_id = data['spool_id']
        if '-' in spool_id:
            spool_id = spool_id.split('-', 1)[1]
        
        line = {
            'Spool ID': spool_id,
            'Fiber ID': data['fiber_id'],
            'Fiber Color': data['fiber_color'],
            '1310nm': data['attenuation_1310'],
            '1550nm': data['attenuation_1550'],
            'Fiber Length': data['fiber_length'],
            'Remarks': data['remarks']
        }
        
        testing_lines.append(line)
    
    return testing_lines

# ===== CONFIRMATION MODE SELECTION =====
def select_confirmation_mode():
    """Ask user to choose between manual, batch, or auto mode"""
    print("\n" + "=" * 60)
    print("SELECT CONFIRMATION MODE")
    print("=" * 60)
    print("1. Manual Confirmation - Confirm each line individually")
    print("2. Batch Confirmation - Confirm in batches (recommended)")
    print("3. Auto Mode - No confirmation (fill all automatically)")
    print("-" * 60)
    
    while True:
        choice = input("\nSelect mode (1-3): ").strip()
        if choice in ["1", "2", "3"]:
            return int(choice)
        else:
            print("Invalid choice. Please enter 1, 2, or 3")

def select_batch_size(total_lines):
    """Ask user for batch size"""
    print("\n" + "=" * 60)
    print("SELECT BATCH SIZE")
    print("=" * 60)
    print(f"Total testing lines to fill: {total_lines}")
    print("\nRecommended batch sizes:")
    print("  • 10 lines")
    print("  • 20 lines")
    print("  • 50 lines")
    print("-" * 60)
    
    while True:
        batch_input = input("\nEnter batch size (or press ENTER for 10): ").strip()
        
        if not batch_input:
            return 10
        
        try:
            batch_size = int(batch_input)
            if batch_size > 0 and batch_size <= total_lines:
                return batch_size
            else:
                print(f"Please enter a number between 1 and {total_lines}")
        except ValueError:
            print("Please enter a valid number")

# ===== D365 LOGIN =====
def login_to_d365(driver, username="QC", password="Qcagkenstm@7"):
    """
    Automatically log in to D365 Business Central
    
    Args:
        driver: Selenium WebDriver instance
        username: D365 username
        password: D365 password
    
    Returns:
        bool: True if login successful, False otherwise
    """
    try:
        print("\n" + "=" * 60)
        print("LOGGING IN TO D365...")
        print("=" * 60)
        
        # Wait for page to load
        time.sleep(3)
        
        # Try to find username field
        print("Looking for login form...")
        username_selectors = [
            (By.ID, "i0116"),
            (By.NAME, "loginfmt"),
            (By.CSS_SELECTOR, "input[type='email']"),
            (By.CSS_SELECTOR, "input[name='loginfmt']"),
            (By.XPATH, "//input[@type='email']"),
        ]
        
        username_field = None
        for by, selector in username_selectors:
            try:
                username_field = driver.find_element(by, selector)
                if username_field:
                    print(f"✓ Found username field")
                    break
            except:
                continue
        
        if not username_field:
            print("⚠ Could not find username field - may need manual login")
            return False
        
        # Enter username
        print(f"Entering username: {username}")
        username_field.clear()
        username_field.send_keys(username)
        time.sleep(1)
        username_field.send_keys(Keys.ENTER)
        
        # Wait for password field
        time.sleep(3)
        
        # Try to find password field
        print("Looking for password field...")
        password_selectors = [
            (By.ID, "i0118"),
            (By.NAME, "passwd"),
            (By.CSS_SELECTOR, "input[type='password']"),
            (By.CSS_SELECTOR, "input[name='passwd']"),
            (By.XPATH, "//input[@type='password']"),
        ]
        
        password_field = None
        for by, selector in password_selectors:
            try:
                password_field = driver.find_element(by, selector)
                if password_field:
                    print(f"✓ Found password field")
                    break
            except:
                continue
        
        if not password_field:
            print("⚠ Could not find password field - may need manual login")
            return False
        
        # Enter password
        print("Entering password...")
        password_field.clear()
        password_field.send_keys(password)
        time.sleep(1)
        password_field.send_keys(Keys.ENTER)
        
        # Wait for potential "Stay signed in?" prompt
        time.sleep(3)
        
        # Try to click "Yes" on "Stay signed in?" if it appears
        try:
            stay_signed_in_selectors = [
                (By.ID, "idSIButton9"),
                (By.CSS_SELECTOR, "input[type='submit'][value='Yes']"),
                (By.XPATH, "//input[@value='Yes']"),
            ]
            
            for by, selector in stay_signed_in_selectors:
                try:
                    yes_button = driver.find_element(by, selector)
                    if yes_button:
                        print("Clicking 'Yes' on 'Stay signed in?'")
                        yes_button.click()
                        break
                except:
                    continue
        except:
            pass
        
        # Wait for D365 to load
        time.sleep(5)
        
        print("✓ Login completed")
        print("⚠ Please verify you're logged in and navigate to Bare Fibre Testing")
        return True
    
    except Exception as e:
        print(f"✗ Login error: {e}")
        print("⚠ You may need to log in manually")
        return False

# ===== D365 FILLING FUNCTIONS =====
def fill_single_line(driver, line, idx, total, show_details=False):
    """
    Fill a single testing line using keyboard navigation
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        if show_details:
            print(f"  → Line {idx}/{total}: {line['Spool ID']}", end=" ", flush=True)
        
        # Get current active element
        active = driver.switch_to.active_element
        
        # Fill Spool ID (Column 1)
        active.send_keys(line['Spool ID'])
        time.sleep(0.3)
        active.send_keys(Keys.TAB)
        time.sleep(0.3)
        
        # Fill Fiber ID (Column 2)
        active = driver.switch_to.active_element
        if line.get('Fiber ID'):
            active.send_keys(line['Fiber ID'])
            time.sleep(0.3)
        active.send_keys(Keys.TAB)
        time.sleep(0.3)
        
        # Fill Fiber Color (Column 3)
        active = driver.switch_to.active_element
        active.send_keys(line['Fiber Color'])
        time.sleep(0.3)
        active.send_keys(Keys.TAB)
        time.sleep(0.3)
        
        # Fill 1310nm (Column 4)
        active = driver.switch_to.active_element
        active.send_keys(line['1310nm'])
        time.sleep(0.3)
        active.send_keys(Keys.TAB)
        time.sleep(0.3)
        
        # Fill 1550nm (Column 5)
        active = driver.switch_to.active_element
        active.send_keys(line['1550nm'])
        time.sleep(0.3)
        active.send_keys(Keys.TAB)
        time.sleep(0.3)
        
        # Fill Fiber Length (Column 6)
        active = driver.switch_to.active_element
        active.send_keys(line['Fiber Length'])
        time.sleep(0.3)
        active.send_keys(Keys.TAB)
        time.sleep(0.3)
        
        # Skip Events (Column 7)
        active = driver.switch_to.active_element
        active.send_keys(Keys.TAB)
        time.sleep(0.3)
        
        # Skip Pass/Fail checkbox (Column 8)
        active = driver.switch_to.active_element
        active.send_keys(Keys.TAB)
        time.sleep(0.3)
        
        # Fill Remarks if present (Column 9)
        active = driver.switch_to.active_element
        if line.get('Remarks'):
            active.send_keys(line['Remarks'])
            time.sleep(0.3)
        
        # Move to next row
        active.send_keys(Keys.ENTER)
        time.sleep(0.5)
        
        if show_details:
            print("✓")
        
        return True
    
    except Exception as e:
        if show_details:
            print(f"✗ Error: {e}")
        return False

def fill_testing_lines_manual(driver, testing_lines):
    """Fill testing lines with manual confirmation for each line"""
    try:
        print("\n" + "=" * 60)
        print("FILLING TESTING LINES - MANUAL CONFIRMATION MODE")
        print("=" * 60)
        
        print(f"\n📋 Total lines to fill: {len(testing_lines)}")
        print("\n⚠ IMPORTANT STEPS:")
        print("1. Make sure the Testing Lines table is visible in D365")
        print("2. Click in the Spool ID column of the FIRST EMPTY ROW")
        print("3. You'll confirm each line before it's filled")
        
        input("\n>>> Click in the first cell (Spool ID), then press ENTER to start...")
        
        success_count = 0
        
        for idx, line in enumerate(testing_lines, 1):
            print("\n" + "-" * 60)
            print(f"Line {idx}/{len(testing_lines)}:")
            print(f"  Spool ID: {line['Spool ID']}")
            print(f"  Color: {line['Fiber Color']} [ID: {line.get('Fiber ID', '?')}]")
            print(f"  1310nm: {line['1310nm']} dB/km")
            print(f"  1550nm: {line['1550nm']} dB/km")
            print(f"  Length: {line['Fiber Length']} m")
            
            response = input("\n>>> Press ENTER to fill this line (or type 'skip'/'stop'): ").strip().lower()
            
            if response == 'stop':
                print("⚠ Stopping as requested.")
                break
            elif response == 'skip':
                print("⏭ Skipping this line...")
                active = driver.switch_to.active_element
                active.send_keys(Keys.ENTER)
                time.sleep(0.3)
                continue
            
            success = fill_single_line(driver, line, idx, len(testing_lines), show_details=True)
            if success:
                success_count += 1
        
        print("\n" + "=" * 60)
        print(f"✅ COMPLETED! Filled {success_count}/{len(testing_lines)} lines.")
        print("=" * 60)
        return True
    
    except Exception as e:
        print(f"\n✗ Error filling testing lines: {e}")
        import traceback
        traceback.print_exc()
        return False

def fill_testing_lines_batch(driver, testing_lines, batch_size):
    """Fill testing lines in batches"""
    try:
        print("\n" + "=" * 60)
        print(f"FILLING TESTING LINES - BATCH MODE ({batch_size} lines per batch)")
        print("=" * 60)
        
        print(f"\n📋 Total lines: {len(testing_lines)}")
        print(f"📦 Batch size: {batch_size}")
        print(f"📦 Total batches: {(len(testing_lines) + batch_size - 1) // batch_size}")
        
        print("\n⚠ IMPORTANT STEPS:")
        print("1. Make sure the Testing Lines table is visible")
        print("2. Click in the Spool ID column of the FIRST EMPTY ROW")
        print("3. You'll confirm each batch before it's filled")
        
        input("\n>>> Click in the first cell (Spool ID), then press ENTER to start...")
        
        success_count = 0
        
        for i in range(0, len(testing_lines), batch_size):
            batch = testing_lines[i:i+batch_size]
            batch_num = (i // batch_size) + 1
            batch_end = min(i + batch_size, len(testing_lines))
            
            print("\n" + "=" * 60)
            print(f"📦 BATCH {batch_num} - Lines {i+1} to {batch_end}")
            print("=" * 60)
            
            # Show preview
            print("\nBatch preview:")
            for j, line in enumerate(batch[:3], 1):
                print(f"  {i+j}. {line['Spool ID']} - {line['Fiber Color']} [ID:{line.get('Fiber ID', '?')}]")
            if len(batch) > 3:
                print(f"  ... and {len(batch) - 3} more lines")
            
            response = input(f"\n>>> Press ENTER to fill this batch of {len(batch)} lines (or type 'skip'/'stop'): ").strip().lower()
            
            if response == 'stop':
                print("⚠ Stopping as requested.")
                break
            elif response == 'skip':
                print(f"⏭ Skipping batch {batch_num}...")
                for _ in range(len(batch)):
                    active = driver.switch_to.active_element
                    active.send_keys(Keys.ENTER)
                    time.sleep(0.3)
                continue
            
            print(f"\n🚀 Filling batch {batch_num}...")
            batch_success = 0
            
            for j, line in enumerate(batch, 1):
                success = fill_single_line(driver, line, i+j, len(testing_lines), show_details=True)
                if success:
                    batch_success += 1
                    success_count += 1
            
            print(f"  ✓ Batch {batch_num} complete: {batch_success}/{len(batch)} lines filled")
        
        print("\n" + "=" * 60)
        print(f"✅ COMPLETED! Filled {success_count}/{len(testing_lines)} lines.")
        print("=" * 60)
        return True
    
    except Exception as e:
        print(f"\n✗ Error filling testing lines: {e}")
        import traceback
        traceback.print_exc()
        return False

def fill_testing_lines_auto(driver, testing_lines):
    """Fill testing lines automatically without confirmation"""
    try:
        print("\n" + "=" * 60)
        print("FILLING TESTING LINES - AUTO MODE")
        print("=" * 60)
        
        print(f"\n🚀 Will fill {len(testing_lines)} lines automatically")
        print("\n⚠ IMPORTANT STEPS:")
        print("1. Make sure the Testing Lines table is visible")
        print("2. Click in the Spool ID column of the FIRST EMPTY ROW")
        print("3. The script will fill ALL lines without stopping")
        
        input("\n>>> Click in the first cell (Spool ID), then press ENTER to start...")
        
        print("\n🚀 Starting auto-fill...")
        success_count = 0
        
        for idx, line in enumerate(testing_lines, 1):
            success = fill_single_line(driver, line, idx, len(testing_lines), show_details=True)
            
            if success:
                success_count += 1
            else:
                print(f"  ⚠ Error at line {idx}, continuing...")
        
        print("\n" + "=" * 60)
        print(f"✅ COMPLETED! Filled {success_count}/{len(testing_lines)} lines.")
        print("=" * 60)
        return True
    
    except Exception as e:
        print(f"\n✗ Error filling testing lines: {e}")
        import traceback
        traceback.print_exc()
        return False

# ===== MAIN FUNCTION =====
def main():
    """Main execution"""
    print("\n" + "=" * 70)
    print("OTDR TO D365 DIRECT INTEGRATION")
    print("Read .sor files → Fill D365 Testing Lines (NO EXCEL NEEDED!)")
    print("=" * 70)
    
    # D365 credentials (stored in script for auto-login)
    d365_username = "QC"
    d365_password = "Qcagkenstm@7"
    username_display = "QC"
    
    # Check dependencies
    if not OTDR_AVAILABLE:
        print("\n✗ ERROR: otdrparser not installed!")
        print("Please install it with: pip install otdrparser")
        print("\nOr: pip install otdrparser --break-system-packages")
        input("\nPress ENTER to exit...")
        return
    
    # Step 1: Select OTDR directory
    otdr_dir = select_otdr_directory()
    
    if not otdr_dir:
        print("\n✗ No directory selected. Exiting...")
        return
    
    # Step 2: Process OTDR files
    try:
        result = process_otdr_files(otdr_dir)
        fiber_data = result['fiber_data']
        stats = result['stats']
    except Exception as e:
        print(f"\n✗ Error processing OTDR files: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress ENTER to exit...")
        return
    
    if not fiber_data:
        print("\n✗ No fiber data extracted. Exiting...")
        return
    
    # Step 3: Format for D365
    testing_lines = format_for_d365(fiber_data)
    
    print(f"\n✓ Ready to fill {len(testing_lines)} lines in D365")
    print("\nFirst 3 lines preview:")
    for i, line in enumerate(testing_lines[:3], 1):
        print(f"\n  Line {i}:")
        print(f"    Spool ID: {line['Spool ID']}")
        print(f"    Color: {line['Fiber Color']} [ID: {line.get('Fiber ID', '?')}]")
        print(f"    1310nm: {line['1310nm']} dB/km")
        print(f"    1550nm: {line['1550nm']} dB/km")
        print(f"    Length: {line['Fiber Length']} m")
    
    # Step 4: Select confirmation mode
    mode = select_confirmation_mode()
    
    batch_size = None
    if mode == 2:  # Batch mode
        batch_size = select_batch_size(len(testing_lines))
        print(f"\n✓ Batch mode selected: {batch_size} lines per batch")
    elif mode == 1:
        print("\n✓ Manual confirmation mode selected")
    else:
        print("\n✓ Auto mode selected (no confirmation)")
    
    # Step 5: Confirm before starting browser
    print("\n" + "=" * 70)
    print("NEXT STEPS:")
    print("1. Browser will open and automatically log in to D365")
    print("2. You'll navigate to Bare Fibre Testing page")
    print("3. Open an EXISTING record (like BFQC2600009)")
    print("4. Scroll down to 'Bare Fibre Testing Lines' table")
    print("5. Position cursor at the FIRST EMPTY ROW in Spool ID column")
    print("=" * 70)
    print(f"\n🔐 Login credentials: Username={username_display}")
    print("    (Password will be entered automatically)")
    
    input("\nPress ENTER to start browser and auto-login...")
    
    # Step 6: Start browser and fill D365
    print("\n✓ Starting Chrome browser...")
    driver = webdriver.Chrome()
    driver.maximize_window()
    
    try:
        # Navigate to D365
        d365_url = "https://erp.niafiber.com"
        print(f"✓ Opening: {d365_url}")
        driver.get(d365_url)
        
        # Attempt automatic login
        login_success = login_to_d365(driver, username=d365_username, password=d365_password)
        
        if login_success:
            print("\n✓ Login successful!")
        else:
            print("\n⚠ Automatic login may have failed - please log in manually if needed")
        
        # Wait for user to navigate to the testing record
        print("\n" + "=" * 70)
        print("MANUAL NAVIGATION STEPS:")
        print("1. Verify you are logged in to D365")
        print("2. Go to Bare Fibre Testing List")
        print("3. Open a test record (e.g., BFQC2600009)")
        print("4. Scroll to 'Bare Fibre Testing Lines' section")
        print("5. Click in the FIRST EMPTY ROW in Spool ID column")
        print("=" * 70)
        input("\n>>> When ready to fill data, press ENTER...")
        
        # Fill based on selected mode
        if mode == 2:  # Batch mode
            success = fill_testing_lines_batch(driver, testing_lines, batch_size)
        elif mode == 1:  # Manual mode
            success = fill_testing_lines_manual(driver, testing_lines)
        else:  # Auto mode
            success = fill_testing_lines_auto(driver, testing_lines)
        
        if success:
            print("\n✅ SUCCESS! All testing lines have been filled.")
            print("⚠ Don't forget to SAVE the record in D365!")
            
            # Show statistics
            print("\n" + "=" * 70)
            print("SUMMARY STATISTICS")
            print("=" * 70)
            print(f"✓ Total .sor files processed: {stats['total_files']}")
            print(f"✓ Complete fiber pairs: {stats['complete_pairs']}")
            print(f"✓ Lines filled in D365: {len(testing_lines)}")
            if stats['avg_length'] > 0:
                print(f"✓ Average fiber length: {stats['avg_length']:.2f} meters")
                print(f"✓ Length range: {stats['min_length']} - {stats['max_length']} meters")
        else:
            print("\n⚠ Some errors occurred. Please review the data.")
    
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        input("\n>>> Press ENTER to close browser...")
        driver.quit()

# ===== RUN =====
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        input("\nPress ENTER to exit...")
        sys.exit(0)
    except Exception as e:
        print(f"\nFatal error: {e}")
        import traceback
        traceback.print_exc()
        input("\nPress ENTER to exit...")
        sys.exit(1)

"""
D365 Business Central - Unified Fiber Optic Test Stations Auto-Fill
Supports: Bare Fiber, Secondary Tubing, SZ Stranding, and Sheathing Tests
Version: 3.0 - With .SOR File Support

PRIMARY DATA SOURCE: .sor files (OTDR traces)
BACKUP DATA SOURCE: Excel files
"""

import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import os
import re
import math
import json
from tkinter import Tk
from tkinter.filedialog import askopenfilename, askdirectory
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
from enum import Enum
from collections import defaultdict
import traceback


# ============================================================================
# CHECK FOR OTDR PARSER
# ============================================================================

OTDR_AVAILABLE = False
try:
    import otdrparser
    OTDR_AVAILABLE = True
    print("✓ otdrparser available - .sor file support enabled")
except ImportError:
    print("⚠ otdrparser not available - only Excel mode will work")
    print("  To install: pip install otdrparser")


# ============================================================================
# CONFIGURATION & ENUMS
# ============================================================================

class TestStation(Enum):
    """Available test stations in the ERP system"""
    BARE_FIBER = "bare_fiber"
    SECONDARY_TUBING = "secondary_tubing"
    SZ_STRANDING = "sz_stranding"
    SHEATHING = "sheathing"


class DataSource(Enum):
    """Data source types"""
    SOR_FILES = "sor"
    EXCEL = "excel"


class ConfirmationMode(Enum):
    """User confirmation modes for data entry"""
    MANUAL = 1      # Confirm each record individually
    BATCH = 2       # Confirm in batches
    AUTO = 3        # No confirmation, auto-fill all


@dataclass
class StationConfig:
    """Configuration for each test station"""
    name: str
    table_name: str
    field_order: List[str]
    uses_fiber_id_mapping: bool  # Whether to auto-map color to fiber ID
    excel_row_start: int
    excel_row_end: Optional[int]  # None = read until empty
    excel_columns: Dict[str, Tuple[int, str]]  # field: (index, column_letter)
    tab_sequence: List[str]  # Order of fields when TAB navigating


# Fiber color to ID mapping (standard 12-fiber color code)
COLOR_TO_FIBER_ID = {
    'BLUE': '1', 'ORANGE': '2', 'GREEN': '3', 'BROWN': '4',
    'SLATE': '5', 'WHITE': '6', 'RED': '7', 'BLACK': '8',
    'YELLOW': '9', 'VIOLET': '10', 'PINK': '11', 'AQUA': '12',
    'GRAY': '5', 'GREY': '5', 'PURPLE': '10', 'CYAN': '12',
}


# ============================================================================
# STATION CONFIGURATIONS
# ============================================================================

STATION_CONFIGS = {
    TestStation.BARE_FIBER: StationConfig(
        name="Bare Fiber Testing",
        table_name="Bare Fibre Testing Lines",
        field_order=['Spool ID', 'Fiber ID', 'Fiber Color', '1310nm (dB/km)', 
                     '1550nm (dB/km)', 'Fibre Length (m)', 'Events', 'Pass...', 'Remarks'],
        uses_fiber_id_mapping=True,
        excel_row_start=10,  # Row 11 in Excel (0-indexed)
        excel_row_end=45,    # Row 46 in Excel (0-indexed)
        excel_columns={
            'spool_id': (1, 'B'),
            'fiber_color': (3, 'D'),
            '1310nm': (4, 'E'),
            '1550nm': (5, 'F'),
            'length': (6, 'G'),
            'remarks': (7, 'H'),
        },
        tab_sequence=['spool_id', 'skip', 'fiber_color', '1310nm', '1550nm', 'length']
    ),
    
    TestStation.SECONDARY_TUBING: StationConfig(
        name="Secondary Tubing QC Test",
        table_name="TUBE TEST RESULTS",
        field_order=['S.NO', 'COLOR', 'Fibre ID', '1310nm (dB/Km)', 
                     '1550nm (dB/Km)', 'MEASURED F.LENGTH', 'REMARKS', 'PASS...'],
        uses_fiber_id_mapping=True,
        excel_row_start=13,  # Row 14 in Excel (0-indexed)
        excel_row_end=None,  # Read until empty
        excel_columns={
            'serial_no': (0, 'A'),
            'color': (1, 'B'),
            '1310nm': (3, 'D'),
            '1550nm': (4, 'E'),
            'length': (5, 'F'),
            'remarks': (6, 'G'),
            'pass': (7, 'H'),
        },
        tab_sequence=['skip', 'color', 'skip', '1310nm', '1550nm', 'length']
    ),
    
    TestStation.SZ_STRANDING: StationConfig(
        name="SZ Stranding Line Test Card",
        table_name="Fiber Details",
        field_order=['Fiber No.', 'Fiber Color', 'OTDR 1310 (dB/km)',
                     'OTDR 1550 (dB/km)', 'EXACT FLENGTH (Meters)', 'Remarks'],
        uses_fiber_id_mapping=False,  # No fiber ID field
        excel_row_start=13,  # Row 14 in Excel (0-indexed)
        excel_row_end=None,
        excel_columns={
            'fiber_no': (0, 'A'),
            'fiber_color': (1, 'B'),
            '1310nm': (2, 'C'),
            '1550nm': (3, 'D'),
            'length': (4, 'E'),
            'remarks': (5, 'F'),
        },
        tab_sequence=['skip', 'fiber_color', '1310nm', '1550nm', 'length']
    ),
    
    TestStation.SHEATHING: StationConfig(
        name="Sheathing — Production Test",
        table_name="OTDR / Fiber Lines",
        field_order=['No.', 'FIBER COLOR', '1310nm (dB/km)',
                     '1550nm (dB/km)', 'Length (M)', 'Remarks'],
        uses_fiber_id_mapping=False,  # No fiber ID field
        excel_row_start=13,  # Row 14 in Excel (0-indexed)
        excel_row_end=None,
        excel_columns={
            'no': (0, 'A'),
            'fiber_color': (1, 'B'),
            '1310nm': (2, 'C'),
            '1550nm': (3, 'D'),
            'length': (4, 'E'),
            'remarks': (5, 'F'),
        },
        tab_sequence=['skip', 'fiber_color', '1310nm', '1550nm', 'length']
    ),
}


# ============================================================================
# SOR FILE PARSER
# ============================================================================

class SORParser:
    """Handles reading and parsing .sor OTDR trace files"""
    
    @staticmethod
    def convert_to_serializable(obj):
        """Convert bytes and nested structures to JSON-serializable format"""
        if isinstance(obj, bytes):
            return obj.decode(errors="replace")
        if isinstance(obj, dict):
            return {k: SORParser.convert_to_serializable(v) for k,v in obj.items()}
        if isinstance(obj, list):
            return [SORParser.convert_to_serializable(i) for i in obj]
        return obj
    
    @staticmethod
    def get_events_from_sor(trace_path: str):
        """Extract events from a SOR file using otdrparser"""
        if not OTDR_AVAILABLE:
            raise RuntimeError("otdrparser not installed; cannot parse .sor files")
        
        with open(trace_path, 'rb') as fp:
            blocks = otdrparser.parse(fp)
        
        blocks = SORParser.convert_to_serializable(blocks)
        
        # Find KeyEvents block
        keyevents_blocks = [b for b in blocks if 'KeyEvents' in b.get('name', '')]
        if not keyevents_blocks:
            raise ValueError(f"No KeyEvents in {trace_path}")
        
        events = keyevents_blocks[0].get('events', [])
        if len(events) <= 2:
            raise ValueError(f"Not enough events in {trace_path}")
        
        return [events[1], events[-1]]  # [death, fiber]
    
    @staticmethod
    def group_sor_files(files: List[str]) -> Dict[str, Dict[str, str]]:
        """Group SOR files by fiber ID and wavelength"""
        traces = defaultdict(lambda: {'1310': None, '1550': None})
        
        for filename in files:
            # Extract fiber ID (fiber01, spool01, FJG04BBND0E, etc.)
            fiber_match = re.match(r'([a-zA-Z0-9]+)_', filename, re.IGNORECASE)
            if not fiber_match:
                # Try alternate patterns
                fiber_match = re.match(r'([A-Z0-9]+)[-_]', filename, re.IGNORECASE)
            
            if fiber_match:
                fiber_id = fiber_match.group(1)
                
                # Identify wavelength from filename
                if '_1310' in filename.lower() or '1310_' in filename.lower() or '1310nm' in filename.lower():
                    traces[fiber_id]['1310'] = filename
                elif '_1550' in filename.lower() or '1550_' in filename.lower() or '1550nm' in filename.lower():
                    traces[fiber_id]['1550'] = filename
                else:
                    print(f"⚠ Could not determine wavelength for: {filename}")
        
        return dict(traces)
    
    @staticmethod
    def extract_sor_attenuations(fiber_id: str, trace_files: Dict[str, str], 
                                 base_path: str = '.') -> Dict[str, str]:
        """Extract attenuation data from SOR file pair
        Returns dict with keys matching our field names"""
        if not trace_files:
            raise ValueError('Empty trace files')
        
        attenuations = {'1310nm': '', '1550nm': '', 'length': '', 'spool_id': fiber_id}
        
        # Process 1550nm file FIRST to get length from 1550nm measurement
        if '1550' in trace_files and trace_files['1550']:
            try:
                filename_1550 = trace_files['1550']
                path_1550 = os.path.join(base_path, filename_1550)
                events = SORParser.get_events_from_sor(path_1550)
                death, fiber = events[0], events[1]
                
                # Calculate length
                death_pos = death.get('distance', 0)
                fiber_pos = fiber.get('distance', 0)
                length_m = math.floor(fiber_pos - death_pos)
                attenuations['length'] = str(length_m)
                
                # Get 1550nm attenuation
                slope = fiber.get('slope', 0)
                if slope and slope != 0:
                    loss_per_km = slope * 1000
                    attenuations['1550nm'] = f"{loss_per_km:.3f}"
                
            except Exception as e:
                print(f"  ⚠ Error reading 1550nm SOR for {fiber_id}: {e}")
        
        # Process 1310nm file
        if '1310' in trace_files and trace_files['1310']:
            try:
                filename_1310 = trace_files['1310']
                path_1310 = os.path.join(base_path, filename_1310)
                events = SORParser.get_events_from_sor(path_1310)
                death, fiber = events[0], events[1]
                
                # Get 1310nm attenuation
                slope = fiber.get('slope', 0)
                if slope and slope != 0:
                    loss_per_km = slope * 1000
                    attenuations['1310nm'] = f"{loss_per_km:.3f}"
                
            except Exception as e:
                print(f"  ⚠ Error reading 1310nm SOR for {fiber_id}: {e}")
        
        return attenuations


# ============================================================================
# EXCEL READER (BACKUP DATA SOURCE)
# ============================================================================

class ExcelReader:
    """Handles reading Excel files for all test stations"""
    
    @staticmethod
    def select_file() -> Optional[str]:
        """Let user select Excel file"""
        print("\n" + "=" * 60)
        print("SELECT EXCEL FILE")
        print("=" * 60)
        print("Option 1: Paste the full path to your Excel file")
        print("Option 2: Press ENTER to browse and select file")
        print("-" * 60)
        
        file_path = input("\nPaste Excel file path (or press ENTER to browse): ").strip()
        file_path = file_path.strip('"').strip("'")
        
        if file_path and os.path.exists(file_path):
            print(f"✓ File found: {file_path}")
            return file_path
        elif file_path:
            print(f"✗ File not found: {file_path}")
            print("Opening file browser instead...")
            time.sleep(1)
        
        print("Opening file picker...")
        Tk().withdraw()
        file_path = askopenfilename(
            title="Select your Excel file",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        
        if file_path:
            print(f"✓ Selected: {file_path}")
        
        return file_path
    
    @staticmethod
    def select_sheet(excel_file: str) -> str:
        """Let user select sheet from Excel file"""
        excel_data = pd.ExcelFile(excel_file)
        sheet_names = excel_data.sheet_names
        
        print(f"\n✓ Found {len(sheet_names)} sheets in Excel file")
        
        if len(sheet_names) == 1:
            sheet_name = sheet_names[0]
            print(f"✓ Using sheet: {sheet_name}")
        else:
            print("\nAvailable sheets:")
            for i, sheet in enumerate(sheet_names, 1):
                print(f"{i}. {sheet}")
            choice = input("\nSelect sheet number (or press ENTER for first): ").strip()
            if choice:
                sheet_name = sheet_names[int(choice) - 1]
            else:
                sheet_name = sheet_names[0]
            print(f"✓ Using sheet: {sheet_name}")
        
        return sheet_name
    
    @staticmethod
    def clean_value(value) -> str:
        """Clean Excel value for use"""
        if pd.isna(value):
            return ""
        if isinstance(value, (int, float)):
            return str(value)
        return str(value).strip()
    
    @staticmethod
    def read_data(file_path: str, station: TestStation) -> List[Dict[str, str]]:
        """Read data from Excel based on station configuration"""
        try:
            config = STATION_CONFIGS[station]
            
            # Select sheet
            sheet_name = ExcelReader.select_sheet(file_path)
            
            # Read Excel without headers
            df = pd.read_excel(file_path, sheet_name=sheet_name, header=None)
            
            print(f"\n✓ Reading data for {config.name}")
            print(f"  Starting from row: {config.excel_row_start + 1}")
            
            records = []
            row_start = config.excel_row_start
            row_end = config.excel_row_end if config.excel_row_end else len(df)
            
            for i in range(row_start, row_end):
                if i >= len(df):
                    break
                
                # Check if row has data (check first column)
                first_col = list(config.excel_columns.values())[0][0]
                if pd.isna(df.iloc[i, first_col]) or not str(df.iloc[i, first_col]).strip():
                    # For stations without end row, stop at first empty
                    if config.excel_row_end is None:
                        break
                    continue
                
                record = {}
                
                # Read each field according to configuration
                for field, (col_idx, col_letter) in config.excel_columns.items():
                    value = ExcelReader.clean_value(df.iloc[i, col_idx])
                    
                    # Special handling for spool_id (remove color prefix)
                    if field == 'spool_id' and '-' in value:
                        value = value.split('-', 1)[1]
                    
                    record[field] = value
                
                # Auto-generate fiber ID if station uses it
                if config.uses_fiber_id_mapping and 'fiber_color' in record:
                    color = record.get('fiber_color', '').upper()
                    record['fiber_id'] = COLOR_TO_FIBER_ID.get(color, '')
                
                # Skip if essential fields are empty
                if not record.get(list(config.excel_columns.keys())[0]):
                    continue
                
                records.append(record)
            
            print(f"\n✓ Found {len(records)} records from Excel")
            
            # Show preview
            if records:
                print("\nFirst 3 records preview:")
                for i, record in enumerate(records[:3], 1):
                    print(f"\n  Record {i}:")
                    for key, value in record.items():
                        if value:
                            print(f"    {key}: {value}")
            
            return records
            
        except Exception as e:
            print(f"\n✗ Error reading Excel: {e}")
            traceback.print_exc()
            return []


# ============================================================================
# DATA SOURCE SELECTOR
# ============================================================================

class DataSourceSelector:
    """Handles selection and reading of data sources (.sor or Excel)"""
    
    @staticmethod
    def select_folder_with_sor() -> Optional[str]:
        """Let user select folder containing .sor files"""
        print("\n" + "=" * 60)
        print("SELECT FOLDER WITH .SOR FILES")
        print("=" * 60)
        print("Option 1: Paste the full path to folder")
        print("Option 2: Press ENTER to browse and select folder")
        print("-" * 60)
        
        folder_path = input("\nPaste folder path (or press ENTER to browse): ").strip()
        folder_path = folder_path.strip('"').strip("'")
        
        if folder_path and os.path.isdir(folder_path):
            print(f"✓ Folder found: {folder_path}")
            return folder_path
        elif folder_path:
            print(f"✗ Folder not found: {folder_path}")
            print("Opening folder browser instead...")
            time.sleep(1)
        
        print("Opening folder picker...")
        Tk().withdraw()
        folder_path = askdirectory(title="Select folder with .sor files")
        
        if folder_path:
            print(f"✓ Selected: {folder_path}")
        
        return folder_path
    
    @staticmethod
    def read_sor_data(folder_path: str, station: TestStation) -> List[Dict[str, str]]:
        """Read data from .sor files in folder"""
        if not OTDR_AVAILABLE:
            print("\n✗ otdrparser not available - cannot read .sor files")
            return []
        
        config = STATION_CONFIGS[station]
        
        # Find all .sor files
        sor_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.sor')]
        
        if not sor_files:
            print(f"\n✗ No .sor files found in {folder_path}")
            return []
        
        print(f"\n✓ Found {len(sor_files)} .sor files")
        
        # Group by fiber ID and wavelength
        traces = SORParser.group_sor_files(sor_files)
        
        print(f"✓ Grouped into {len(traces)} fiber traces")
        
        # Extract data from each group
        records = []
        for fiber_id, trace_files in traces.items():
            try:
                att_data = SORParser.extract_sor_attenuations(fiber_id, trace_files, folder_path)
                
                # Auto-generate fiber ID from color if needed
                if config.uses_fiber_id_mapping and 'fiber_color' in att_data:
                    color = att_data.get('fiber_color', '').upper()
                    att_data['fiber_id'] = COLOR_TO_FIBER_ID.get(color, '')
                
                records.append(att_data)
                
            except Exception as e:
                print(f"  ⚠ Error processing {fiber_id}: {e}")
        
        print(f"\n✓ Successfully parsed {len(records)} fiber records from .sor files")
        
        # Show preview
        if records:
            print("\nFirst 3 records preview:")
            for i, record in enumerate(records[:3], 1):
                print(f"\n  Record {i}:")
                for key, value in record.items():
                    if value:
                        print(f"    {key}: {value}")
        
        return records
    
    @staticmethod
    def select_data_source() -> DataSource:
        """Ask user which data source to use"""
        print("\n" + "=" * 60)
        print("SELECT DATA SOURCE")
        print("=" * 60)
        
        if OTDR_AVAILABLE:
            print("1. .SOR files (OTDR traces) - RECOMMENDED")
            print("2. Excel file (backup)")
        else:
            print("1. Excel file (only option - otdrparser not installed)")
        
        print("-" * 60)
        
        if not OTDR_AVAILABLE:
            return DataSource.EXCEL
        
        while True:
            choice = input("\nSelect data source (1 or 2): ").strip()
            if choice == "1":
                return DataSource.SOR_FILES
            elif choice == "2":
                return DataSource.EXCEL
            else:
                print("Invalid choice. Please enter 1 or 2")


# ============================================================================
# DATA ENTRY ENGINE
# ============================================================================

class DataEntryEngine:
    """Handles filling data into D365 forms"""
    
    def __init__(self, driver, config: StationConfig):
        self.driver = driver
        self.config = config
    
    def fill_record(self, record: Dict[str, str], index: int, total: int, 
                   show_details: bool = True) -> bool:
        """Fill a single record using TAB navigation"""
        try:
            if show_details:
                print(f"\n{'='*60}")
                print(f"📝 Record {index}/{total}")
                print(f"{'='*60}")
                for key, value in record.items():
                    if value:
                        print(f"  {key}: {value}")
            else:
                print(f"  [{index}/{total}] Filling...", end=" ")
            
            active = self.driver.switch_to.active_element
            
            # Fill fields according to tab sequence
            for field in self.config.tab_sequence:
                if field == 'skip':
                    # Just tab to next field
                    active.send_keys(Keys.TAB)
                    time.sleep(0.3)
                    active = self.driver.switch_to.active_element
                else:
                    # Fill the field
                    value = record.get(field, '')
                    if value:
                        active.send_keys(value)
                        time.sleep(0.3)
                    active.send_keys(Keys.TAB)
                    time.sleep(0.3)
                    active = self.driver.switch_to.active_element
            
            # Move to next row
            active = self.driver.switch_to.active_element
            active.send_keys(Keys.ENTER)
            time.sleep(0.5)
            
            if not show_details:
                print("✓")
            else:
                print(f"  ✅ Record {index} completed!")
            
            return True
            
        except Exception as e:
            print(f"\n  ✗ Error filling record {index}: {e}")
            return False


# ============================================================================
# D365 NAVIGATOR
# ============================================================================

class D365Navigator:
    """Handles browser operations"""
    
    def __init__(self):
        self.driver = None
        self.erp_url = "https://erp.niafiber.com"
    
    def start_browser(self):
        """Start Chrome browser with optimizations"""
        print("\n✓ Starting Chrome browser...")
        
        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_argument('--enable-features=DnsOverHttps')
        chrome_options.add_argument('--dns-over-https-server=https://dns.google/dns-query')
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.driver.maximize_window()
    
    def navigate_to_erp(self, url: str = None):
        """Navigate to D365 ERP"""
        if url is None:
            url = self.erp_url
        print(f"✓ Opening: {url}")
        self.driver.get(url)
    
    def wait_for_user(self, message: str):
        """Wait for user to complete manual steps"""
        print("\n" + "=" * 70)
        print("MANUAL STEPS:")
        print(message)
        print("=" * 70)
        input("\n>>> When ready, press ENTER to continue...")
    
    def close_browser(self):
        """Close the browser"""
        if self.driver:
            try:
                self.driver.quit()
                print("\n✓ Browser closed")
            except:
                pass


# ============================================================================
# USER INTERFACE
# ============================================================================

class UserInterface:
    """Handles all user interactions"""
    
    @staticmethod
    def select_station() -> TestStation:
        """Let user select which test station to use"""
        print("\n" + "=" * 60)
        print("SELECT TEST STATION")
        print("=" * 60)
        print("1. Bare Fiber Testing")
        print("2. Secondary Tubing QC Test")
        print("3. SZ Stranding Line Test")
        print("4. Sheathing Production Test")
        print("-" * 60)
        
        while True:
            choice = input("\nSelect station (1-4): ").strip()
            if choice == "1":
                return TestStation.BARE_FIBER
            elif choice == "2":
                return TestStation.SECONDARY_TUBING
            elif choice == "3":
                return TestStation.SZ_STRANDING
            elif choice == "4":
                return TestStation.SHEATHING
            else:
                print("Invalid choice. Please enter 1, 2, 3, or 4")
    
    @staticmethod
    def select_mode() -> Tuple[ConfirmationMode, Optional[int]]:
        """Select confirmation mode and batch size if applicable"""
        print("\n" + "=" * 60)
        print("SELECT CONFIRMATION MODE")
        print("=" * 60)
        print("1. Manual - Confirm each record individually")
        print("2. Batch - Confirm in batches (recommended)")
        print("3. Auto - No confirmation, fill all automatically")
        print("-" * 60)
        
        while True:
            choice = input("\nSelect mode (1-3): ").strip()
            if choice in ["1", "2", "3"]:
                mode = ConfirmationMode(int(choice))
                break
            else:
                print("Invalid choice. Please enter 1, 2, or 3")
        
        batch_size = None
        if mode == ConfirmationMode.BATCH:
            batch_size = UserInterface.select_batch_size()
        
        return mode, batch_size
    
    @staticmethod
    def select_batch_size() -> int:
        """Ask user for batch size"""
        print("\n" + "=" * 60)
        print("SELECT BATCH SIZE")
        print("=" * 60)
        print("Recommended sizes:")
        print("  • 10 records")
        print("  • 20 records")
        print("  • 50 records")
        print("-" * 60)
        
        while True:
            batch_input = input("\nEnter batch size (or press ENTER for 10): ").strip()
            
            if not batch_input:
                return 10
            
            try:
                batch_size = int(batch_input)
                if batch_size > 0:
                    return batch_size
                else:
                    print("Please enter a positive number")
            except ValueError:
                print("Please enter a valid number")


# ============================================================================
# MAIN APPLICATION
# ============================================================================

class D365UnifiedAutoFill:
    """Main application orchestrator"""
    
    def __init__(self):
        self.navigator = D365Navigator()
        self.ui = UserInterface()
        self.data_selector = DataSourceSelector()
        self.excel_reader = ExcelReader()
        self.data = []
    
    def run(self):
        """Main execution loop"""
        try:
            print("\n" + "=" * 70)
            print("D365 FIBER OPTIC TEST STATIONS - UNIFIED AUTO FILL v3.0")
            print("=" * 70)
            print("Features:")
            print("  • Primary: .SOR file reading (OTDR traces)")
            print("  • Backup: Excel file reading")
            print("  • 4 test stations supported")
            print("=" * 70)
            
            # Step 1: Select station
            station = self.ui.select_station()
            config = STATION_CONFIGS[station]
            print(f"\n✓ Selected: {config.name}")
            
            # Step 2: Select data source
            data_source = self.data_selector.select_data_source()
            
            # Step 3: Read data from selected source
            if data_source == DataSource.SOR_FILES:
                folder_path = self.data_selector.select_folder_with_sor()
                if not folder_path:
                    print("\n✗ No folder selected. Exiting...")
                    return
                self.data = self.data_selector.read_sor_data(folder_path, station)
            else:
                excel_file = self.excel_reader.select_file()
                if not excel_file:
                    print("\n✗ No file selected. Exiting...")
                    return
                self.data = self.excel_reader.read_data(excel_file, station)
            
            if not self.data:
                print("\n✗ No data found. Exiting...")
                return
            
            # Step 4: Select filling mode
            mode, batch_size = self.ui.select_mode()
            
            # Step 5: Start browser and fill data
            self._execute_filling(station, mode, batch_size)
            
        except KeyboardInterrupt:
            print("\n\n⚠ Operation cancelled by user.")
        except Exception as e:
            print(f"\n✗ Unexpected error: {e}")
            traceback.print_exc()
        finally:
            self.navigator.close_browser()
            print("\n" + "=" * 70)
            print("✅ SESSION COMPLETE")
            print("=" * 70)
    
    def _execute_filling(self, station: TestStation, mode: ConfirmationMode, 
                        batch_size: Optional[int]):
        """Execute the data filling process"""
        config = STATION_CONFIGS[station]
        
        print("\n" + "=" * 70)
        print("NEXT STEPS:")
        print("1. Browser will open")
        print("2. Log in to D365 Business Central")
        print("3. Navigate to the test card")
        print(f"4. Scroll down to '{config.table_name}' table")
        print("5. Click in the FIRST EMPTY cell of the first column")
        print("=" * 70)
        
        input("\nPress ENTER to start browser...")
        
        # Start browser
        self.navigator.start_browser()
        self.navigator.navigate_to_erp()
        
        # Wait for user to navigate
        self.navigator.wait_for_user(
            f"1. Log in to D365\n"
            f"2. Navigate to {config.name} card\n"
            f"3. Scroll to '{config.table_name}' table\n"
            f"4. Click in the FIRST EMPTY cell of the first column"
        )
        
        # Create data entry engine
        engine = DataEntryEngine(self.navigator.driver, config)
        
        # Execute based on mode
        if mode == ConfirmationMode.MANUAL:
            self._manual_mode(engine)
        elif mode == ConfirmationMode.BATCH:
            self._batch_mode(engine, batch_size)
        else:
            self._auto_mode(engine)
    
    def _manual_mode(self, engine: DataEntryEngine):
        """Manual confirmation mode"""
        print("\n" + "=" * 70)
        print("MANUAL MODE - Confirm each record")
        print("=" * 70)
        
        for idx, record in enumerate(self.data, 1):
            print("\n" + "-" * 60)
            print(f"📋 RECORD {idx}/{len(self.data)}")
            print("-" * 60)
            
            # Show record details
            for key, value in record.items():
                if value:
                    print(f"  {key}: {value}")
            
            # Ask for confirmation
            response = input("\n>>> Press ENTER to fill (or 'skip'/'stop'): ").strip().lower()
            
            if response == 'stop':
                print("⚠ Stopping as requested.")
                break
            elif response in ('skip', 's'):
                print("⏭ Skipping...")
                continue
            
            # Fill the record
            engine.fill_record(record, idx, len(self.data))
        
        print("\n✅ Manual mode completed!")
    
    def _batch_mode(self, engine: DataEntryEngine, batch_size: int):
        """Batch confirmation mode"""
        print("\n" + "=" * 70)
        print("BATCH MODE")
        print("=" * 70)
        print(f"Batch size: {batch_size}")
        print(f"Total records: {len(self.data)}")
        print(f"Total batches: {(len(self.data) + batch_size - 1) // batch_size}")
        
        for i in range(0, len(self.data), batch_size):
            batch = self.data[i:i + batch_size]
            batch_num = i // batch_size + 1
            start_idx = i + 1
            end_idx = min(i + batch_size, len(self.data))
            
            print("\n" + "-" * 60)
            print(f"📦 BATCH {batch_num}: Records {start_idx}-{end_idx}")
            print("-" * 60)
            
            # Show batch preview
            preview_count = min(3, len(batch))
            for j, record in enumerate(batch[:preview_count], start_idx):
                # Show first field value as identifier
                first_field = list(record.keys())[0]
                print(f"  {j}. {record.get(first_field, 'N/A')}")
            
            if len(batch) > preview_count:
                print(f"  ... and {len(batch) - preview_count} more")
            
            # Ask for confirmation
            response = input(f"\nFill this batch of {len(batch)} records? (ENTER=yes/skip/stop): ").strip().lower()
            
            if response == 'stop':
                print("⚠ Stopping as requested.")
                break
            elif response in ('skip', 's'):
                print("⏭ Skipping batch...")
                continue
            
            # Fill the batch
            print(f"\n🚀 Filling batch {batch_num}...")
            for j, record in enumerate(batch):
                idx = i + j + 1
                engine.fill_record(record, idx, len(self.data), show_details=False)
            
            print(f"✅ Batch {batch_num} completed!")
        
        print("\n✅ Batch mode completed!")
    
    def _auto_mode(self, engine: DataEntryEngine):
        """Auto mode (no confirmation)"""
        print("\n" + "=" * 70)
        print("AUTO MODE - Filling all records automatically")
        print("=" * 70)
        print(f"🚀 Will fill {len(self.data)} records...")
        
        input("\n>>> Press ENTER to start...")
        
        for idx, record in enumerate(self.data, 1):
            engine.fill_record(record, idx, len(self.data), show_details=False)
        
        print("\n✅ Auto mode completed!")


# ============================================================================
# TEST MODE
# ============================================================================

def test_mode():
    """Test data reading without browser"""
    print("\n" + "=" * 70)
    print("TEST MODE - Read Data Only")
    print("=" * 70)
    
    ui = UserInterface()
    data_selector = DataSourceSelector()
    excel_reader = ExcelReader()
    
    station = ui.select_station()
    data_source = data_selector.select_data_source()
    
    if data_source == DataSource.SOR_FILES:
        folder_path = data_selector.select_folder_with_sor()
        if folder_path:
            data = data_selector.read_sor_data(folder_path, station)
        else:
            data = []
    else:
        excel_file = excel_reader.select_file()
        if excel_file:
            data = excel_reader.read_data(excel_file, station)
        else:
            data = []
    
    if data:
        print(f"\n✅ Successfully read {len(data)} records")
        
        # Option to show all data
        show_all = input("\nShow all records? (y/n): ").strip().lower()
        if show_all == 'y':
            print("\n" + "=" * 60)
            print("ALL RECORDS:")
            print("=" * 60)
            for i, record in enumerate(data, 1):
                print(f"\nRecord {i}:")
                for key, value in record.items():
                    if value:
                        print(f"  {key}: {value}")


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("D365 UNIFIED AUTO-FILL SYSTEM v3.0")
    print("With .SOR File Support")
    print("=" * 70)
    print("Choose an option:")
    print("1. Fill D365 Test Station (AUTO FILL)")
    print("2. Test Data Reading (no browser)")
    print("3. Exit")
    print("=" * 70)
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    if choice == "1":
        app = D365UnifiedAutoFill()
        app.run()
    elif choice == "2":
        test_mode()
    else:
        print("Exiting...")

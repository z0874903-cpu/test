#!/usr/bin/env python3
"""
⚡ Batch File Merger Pro with Time Tracking & Billing
Author: Assistant
Created: 2024-01-15
Version: 2.0
"""

import os
import sys
import time
import json
import shutil
import hashlib
import argparse
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext
from tkinter import font as tkfont
import tkinter.colorchooser as colorchooser
import webbrowser
from queue import Queue
import csv

# ============================
# ENUMS & DATA CLASSES
# ============================
class ProcessingMode(Enum):
    APPEND = "append"
    PREPEND = "prepend"
    REPLACE_SECTION = "replace_section"

class FileType(Enum):
    BATCH = (".bat", ".cmd")
    POWERSHELL = (".ps1",)
    SHELL = (".sh", ".bash")
    PYTHON = (".py",)
    TEXT = (".txt", ".log", ".cfg", ".ini")
    ALL = ("*",)

@dataclass
class MergeConfig:
    """Configuration for merge operations"""
    client_name: str = "Client"
    project_code: str = "PROJ001"
    mode: ProcessingMode = ProcessingMode.APPEND
    add_separator: bool = True
    separator_text: str = '\n' + '═' * 60 + '\n'
    preserve_original: bool = True
    output_suffix: str = '_merged'
    create_backup: bool = True
    backup_folder: str = 'backups'
    encoding: str = 'utf-8'
    add_timestamp: bool = True
    add_merge_info: bool = True
    validate_checksum: bool = True
    max_file_size_mb: int = 10
    file_types: List[str] = None
    
    def __post_init__(self):
        if self.file_types is None:
            self.file_types = [ext for ft in FileType.BATCH.value for ext in ft]

# ============================
# TIME TRACKING MODULE
# ============================
class TimeTracker:
    """Advanced time tracking with billing calculations"""
    
    def __init__(self, client_name: str = "Client", project_code: str = "PROJ001", 
                 billing_rate: float = 100.0):
        self.start_time = time.time()
        self.client_name = client_name
        self.project_code = project_code
        self.billing_rate = billing_rate  # per hour
        self.operations = []
        self.total_files = 0
        self.total_size = 0
        self.paused = False
        self.pause_start = 0
        self.paused_duration = 0
        
    def pause(self):
        """Pause time tracking"""
        if not self.paused:
            self.paused = True
            self.pause_start = time.time()
            
    def resume(self):
        """Resume time tracking"""
        if self.paused:
            self.paused = False
            self.paused_duration += time.time() - self.pause_start
            
    def log_operation(self, operation: str, file_count: int = 1, 
                     file_size: int = 0, details: Dict = None):
        """Log a specific operation with timestamp and details"""
        self.operations.append({
            'timestamp': datetime.now().isoformat(),
            'operation': operation,
            'file_count': file_count,
            'file_size': file_size,
            'details': details or {}
        })
        self.total_files += file_count
        self.total_size += file_size
        
    def get_elapsed_time(self) -> float:
        """Get total elapsed time in seconds (excluding pauses)"""
        if self.paused:
            elapsed = self.pause_start - self.start_time - self.paused_duration
        else:
            elapsed = time.time() - self.start_time - self.paused_duration
        return elapsed
    
    def get_elapsed_time_formatted(self) -> str:
        """Get formatted elapsed time (HH:MM:SS)"""
        elapsed = self.get_elapsed_time()
        td = timedelta(seconds=int(elapsed))
        return str(td)
    
    def generate_report(self) -> Dict:
        """Generate comprehensive billing report"""
        elapsed = self.get_elapsed_time()
        
        # Calculate costs
        billing_units = self.calculate_billing_units()
        total_cost = billing_units * (self.billing_rate / 4)  # 15-min units
        
        return {
            'client_name': self.client_name,
            'project_code': self.project_code,
            'billing_rate': self.billing_rate,
            'start_time': datetime.fromtimestamp(self.start_time).isoformat(),
            'end_time': datetime.now().isoformat(),
            'total_time_seconds': elapsed,
            'total_time_formatted': self.get_elapsed_time_formatted(),
            'total_files_processed': self.total_files,
            'total_size_processed_mb': round(self.total_size / (1024*1024), 2),
            'operations': self.operations,
            'billing_units': billing_units,
            'estimated_cost': round(total_cost, 2),
            'paused_duration_seconds': self.paused_duration
        }
    
    def calculate_billing_units(self) -> float:
        """Calculate billing units (15-minute increments) with rounding rules"""
        total_minutes = self.get_elapsed_time() / 60
        
        # Professional billing rules:
        # First 5 minutes: 0.5 unit (7.5 minutes)
        # After that: round up to nearest 15 minutes
        if total_minutes <= 5:
            return 0.5
        else:
            return (total_minutes + 14) // 15
    
    def save_report(self, output_dir: Path, format: str = "all") -> Tuple[Path, ...]:
        """Save billing report in multiple formats"""
        report = self.generate_report()
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        output_files = []
        
        # JSON Report
        if format in ["json", "all"]:
            json_file = output_dir / f"billing_report_{timestamp}.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2, default=str)
            output_files.append(json_file)
        
        # Text Summary
        if format in ["text", "all"]:
            txt_file = output_dir / f"time_summary_{timestamp}.txt"
            with open(txt_file, 'w', encoding='utf-8') as f:
                self._write_text_report(f, report)
            output_files.append(txt_file)
        
        # CSV Report
        if format in ["csv", "all"]:
            csv_file = output_dir / f"operations_{timestamp}.csv"
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp', 'Operation', 'Files', 'Size (bytes)', 'Details'])
                for op in report['operations']:
                    writer.writerow([
                        op['timestamp'],
                        op['operation'],
                        op['file_count'],
                        op['file_size'],
                        json.dumps(op['details'])
                    ])
            output_files.append(csv_file)
        
        # HTML Report
        if format in ["html", "all"]:
            html_file = output_dir / f"report_{timestamp}.html"
            self._write_html_report(html_file, report)
            output_files.append(html_file)
        
        return tuple(output_files)
    
    def _write_text_report(self, file_obj, report: Dict):
        """Write formatted text report"""
        file_obj.write("╔" + "═" * 70 + "╗\n")
        file_obj.write("║" + " " * 28 + "BILLING REPORT" + " " * 28 + "║\n")
        file_obj.write("╚" + "═" * 70 + "╝\n\n")
        
        file_obj.write(f"Client:          {report['client_name']}\n")
        file_obj.write(f"Project:         {report['project_code']}\n")
        file_obj.write(f"Billing Rate:    ${report['billing_rate']}/hour\n")
        file_obj.write(f"Start Time:      {report['start_time']}\n")
        file_obj.write(f"End Time:        {report['end_time']}\n")
        file_obj.write(f"Total Time:      {report['total_time_formatted']}\n")
        file_obj.write(f"Files Processed: {report['total_files_processed']}\n")
        file_obj.write(f"Total Size:      {report['total_size_processed_mb']} MB\n")
        file_obj.write(f"Billing Units:   {report['billing_units']} (15-min increments)\n")
        file_obj.write(f"Estimated Cost:  ${report['estimated_cost']}\n")
        file_obj.write("─" * 72 + "\n")
        
        if report['operations']:
            file_obj.write("\nOPERATIONS DETAILS:\n")
            file_obj.write("─" * 72 + "\n")
            for op in report['operations']:
                file_obj.write(f"  {op['timestamp'][11:19]} - {op['operation']}")
                if op['file_count'] > 0:
                    file_obj.write(f" ({op['file_count']} files)")
                if op['file_size'] > 0:
                    file_obj.write(f" [{op['file_size']} bytes]")
                file_obj.write("\n")
    
    def _write_html_report(self, file_path: Path, report: Dict):
        """Write HTML report"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Billing Report - {report['project_code']}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
                .container {{ max-width: 900px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                .header {{ text-align: center; margin-bottom: 30px; }}
                .header h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
                .info-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; margin-bottom: 30px; }}
                .info-card {{ background: #f8f9fa; padding: 15px; border-radius: 5px; border-left: 4px solid #3498db; }}
                .highlight {{ background: #e3f2fd; border-left-color: #2196f3; }}
                .cost {{ background: #e8f5e9; border-left-color: #4caf50; font-size: 1.2em; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                th {{ background: #2c3e50; color: white; padding: 12px; text-align: left; }}
                td {{ padding: 10px; border-bottom: 1px solid #ddd; }}
                tr:hover {{ background: #f5f5f5; }}
                .footer {{ margin-top: 30px; text-align: center; color: #7f8c8d; font-size: 0.9em; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>📊 Billing Report</h1>
                </div>
                
                <div class="info-grid">
                    <div class="info-card">
                        <strong>Client:</strong><br>{report['client_name']}
                    </div>
                    <div class="info-card">
                        <strong>Project:</strong><br>{report['project_code']}
                    </div>
                    <div class="info-card">
                        <strong>Start Time:</strong><br>{report['start_time']}
                    </div>
                    <div class="info-card">
                        <strong>End Time:</strong><br>{report['end_time']}
                    </div>
                    <div class="info-card highlight">
                        <strong>Total Time:</strong><br>{report['total_time_formatted']}
                    </div>
                    <div class="info-card highlight">
                        <strong>Files Processed:</strong><br>{report['total_files_processed']}
                    </div>
                    <div class="info-card cost">
                        <strong>Billing Units:</strong><br>{report['billing_units']} × 15min
                    </div>
                    <div class="info-card cost">
                        <strong>Estimated Cost:</strong><br>${report['estimated_cost']}
                    </div>
                </div>
                
                <h3>Operations Log</h3>
                <table>
                    <tr>
                        <th>Time</th>
                        <th>Operation</th>
                        <th>Files</th>
                        <th>Size</th>
                    </tr>
        """
        
        for op in report['operations']:
            html += f"""
                    <tr>
                        <td>{op['timestamp'][11:19]}</td>
                        <td>{op['operation']}</td>
                        <td>{op['file_count']}</td>
                        <td>{self._format_size(op['file_size'])}</td>
                    </tr>
            """
        
        html += f"""
                </table>
                
                <div class="footer">
                    <p>Report generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                    <p>Billing Rate: ${report['billing_rate']}/hour</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(html)
    
    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """Format file size in human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

# ============================
# BATCH FILE MERGER
# ============================
class BatchFileMerger:
    """Advanced batch file merger with multiple processing modes"""
    
    def __init__(self, config: Optional[MergeConfig] = None):
        self.config = config or MergeConfig()
        self.tracker = TimeTracker(
            client_name=self.config.client_name,
            project_code=self.config.project_code
        )
        self.processed_files = []
        self.error_log = []
        
    @staticmethod
    def get_file_checksum(file_path: Path) -> str:
        """Calculate MD5 checksum of a file"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def validate_file(self, file_path: Path) -> Tuple[bool, str]:
        """Validate file before processing"""
        if not file_path.exists():
            return False, "File does not exist"
        
        if not file_path.is_file():
            return False, "Not a regular file"
        
        # Check file size limit
        file_size = file_path.stat().st_size
        if file_size > self.config.max_file_size_mb * 1024 * 1024:
            return False, f"File too large ({file_size/(1024*1024):.1f}MB > {self.config.max_file_size_mb}MB)"
        
        return True, "OK"
    
    def get_batch_files(self, folder_path: Path) -> List[Path]:
        """Get list of batch files from folder with filtering"""
        if not folder_path.exists():
            raise FileNotFoundError(f"Folder not found: {folder_path}")
        
        if not folder_path.is_dir():
            raise ValueError(f"Not a directory: {folder_path}")
        
        batch_files = []
        for pattern in self.config.file_types:
            if pattern == "*":
                batch_files.extend(folder_path.glob("*"))
            else:
                batch_files.extend(folder_path.glob(f"*{pattern}"))
        
        # Remove duplicates and filter only files
        batch_files = sorted(set([f for f in batch_files if f.is_file()]))
        
        return batch_files
    
    def merge_files(self, source_file: Path, merge_file: Path, 
                   output_dir: Optional[Path] = None) -> Tuple[Path, Dict]:
        """Merge content from merge_file into source_file with detailed results"""
        
        # Validate files
        for file_path, name in [(source_file, "Source"), (merge_file, "Merge")]:
            valid, msg = self.validate_file(file_path)
            if not valid:
                raise ValueError(f"{name} file validation failed: {msg}")
        
        # Read files
        try:
            with open(source_file, 'r', encoding=self.config.encoding, errors='replace') as f:
                source_content = f.read()
        except UnicodeDecodeError:
            # Try different encodings
            for encoding in ['latin-1', 'cp1252', 'utf-16']:
                try:
                    with open(source_file, 'r', encoding=encoding) as f:
                        source_content = f.read()
                    break
                except:
                    continue
            else:
                raise ValueError(f"Cannot read source file with any encoding: {source_file}")
        
        with open(merge_file, 'r', encoding=self.config.encoding, errors='replace') as f:
            merge_content = f.read()
        
        # Calculate checksums
        source_checksum = self.get_file_checksum(source_file) if self.config.validate_checksum else None
        
        # Prepare merged content based on mode
        if self.config.mode == ProcessingMode.APPEND:
            merged_content = source_content
            if self.config.add_separator:
                merged_content += self.config.separator_text
            merged_content += merge_content
            
        elif self.config.mode == ProcessingMode.PREPEND:
            merged_content = merge_content
            if self.config.add_separator:
                merged_content += self.config.separator_text
            merged_content += source_content
            
        elif self.config.mode == ProcessingMode.REPLACE_SECTION:
            # Simple implementation - replace a marker if found
            if "{{MERGE_HERE}}" in source_content:
                merged_content = source_content.replace("{{MERGE_HERE}}", merge_content)
            else:
                # Fall back to append
                merged_content = source_content + self.config.separator_text + merge_content
        
        # Add metadata
        if self.config.add_merge_info:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            metadata = f"\n{'#' * 60}\n"
            metadata += f"# Merge Information\n"
            metadata += f"# Source: {source_file.name}\n"
            metadata += f"# Merged: {merge_file.name}\n"
            metadata += f"# Timestamp: {timestamp}\n"
            metadata += f"# Mode: {self.config.mode.value}\n"
            if source_checksum:
                metadata += f"# Source Checksum: {source_checksum}\n"
            metadata += f"{'#' * 60}\n"
            
            if self.config.mode == ProcessingMode.APPEND:
                merged_content += metadata
            else:
                merged_content = metadata + merged_content
        
        # Determine output path
        if output_dir:
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"{source_file.stem}{self.config.output_suffix}{source_file.suffix}"
        else:
            if self.config.preserve_original:
                output_file = source_file.parent / f"{source_file.stem}{self.config.output_suffix}{source_file.suffix}"
            else:
                output_file = source_file
        
        # Create backup if configured
        backup_info = {}
        if self.config.create_backup and source_file.exists() and not self.config.preserve_original:
            backup_dir = source_file.parent / self.config.backup_folder
            backup_dir.mkdir(exist_ok=True)
            backup_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = backup_dir / f"{source_file.stem}.backup_{backup_timestamp}{source_file.suffix}"
            shutil.copy2(source_file, backup_file)
            backup_info = {
                'backup_path': str(backup_file),
                'backup_checksum': self.get_file_checksum(backup_file)
            }
        
        # Write merged content
        with open(output_file, 'w', encoding=self.config.encoding) as f:
            f.write(merged_content)
        
        # Calculate result metrics
        result_info = {
            'source_size': source_file.stat().st_size,
            'merge_size': merge_file.stat().st_size,
            'result_size': output_file.stat().st_size,
            'source_checksum': source_checksum,
            'result_checksum': self.get_file_checksum(output_file) if self.config.validate_checksum else None,
            'backup_info': backup_info,
            'mode': self.config.mode.value
        }
        
        return output_file, result_info
    
    def process_batch(self, batch_folder: Path, merge_file: Path, 
                     output_folder: Optional[Path] = None,
                     progress_callback: Optional[Callable] = None) -> Tuple[List[Path], List[Dict]]:
        """Process all batch files in the folder with progress reporting"""
        
        # Get batch files
        batch_files = self.get_batch_files(batch_folder)
        
        if not batch_files:
            raise ValueError(f"No batch files found in {batch_folder}")
        
        # Log start of batch processing
        self.tracker.log_operation(
            f"Started batch processing from {batch_folder}",
            len(batch_files),
            0,
            {'merge_file': str(merge_file), 'file_count': len(batch_files)}
        )
        
        # Create output directory if specified
        if output_folder:
            output_folder.mkdir(parents=True, exist_ok=True)
        
        processed = []
        results = []
        
        for i, batch_file in enumerate(batch_files, 1):
            try:
                # Call progress callback if provided
                if progress_callback:
                    progress_callback(i, len(batch_files), f"Processing: {batch_file.name}")
                
                output_file, result_info = self.merge_files(batch_file, merge_file, output_folder)
                processed.append(output_file)
                results.append(result_info)
                
                # Log operation
                self.tracker.log_operation(
                    f"Merged {merge_file.name} into {batch_file.name}",
                    1,
                    batch_file.stat().st_size,
                    result_info
                )
                
            except Exception as e:
                error_msg = f"Error processing {batch_file.name}: {str(e)}"
                self.error_log.append({
                    'file': str(batch_file),
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
                self.tracker.log_operation(
                    f"Failed to merge {batch_file.name}",
                    0,
                    0,
                    {'error': str(e)}
                )
                
                if progress_callback:
                    progress_callback(i, len(batch_files), f"Error: {batch_file.name}")
        
        return processed, results
    
    def save_error_log(self, output_dir: Path) -> Path:
        """Save error log to file"""
        if not self.error_log:
            return None
        
        error_file = output_dir / f"error_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(error_file, 'w', encoding='utf-8') as f:
            json.dump(self.error_log, f, indent=2)
        
        return error_file

# ============================
# MODERN GUI INTERFACE
# ============================
class ModernButton(ttk.Button):
    """Custom styled button"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.configure(style='Accent.TButton')

class BatchMergerGUI:
    """Modern graphical interface for batch file merger"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("⚡ Batch Merger Pro v2.0")
        self.root.geometry("1000x700")
        self.root.minsize(900, 600)
        
        # Set icon (if available)
        try:
            self.root.iconbitmap('icon.ico')
        except:
            pass
        
        # Configure styles
        self.setup_styles()
        
        # Initialize merger
        self.merger = BatchFileMerger()
        self.is_processing = False
        self.progress_queue = Queue()
        
        # Setup UI
        self.setup_ui()
        
        # Start progress monitor
        self.monitor_progress()
    
    def setup_styles(self):
        """Setup modern ttk styles"""
        style = ttk.Style()
        
        # Configure colors
        bg_color = '#f0f0f0'
        accent_color = '#3498db'
        success_color = '#2ecc71'
        warning_color = '#f39c12'
        danger_color = '#e74c3c'
        
        style.theme_use('clam')
        
        # Configure styles
        style.configure('Title.TLabel', font=('Segoe UI', 18, 'bold'), 
                       foreground='#2c3e50')
        style.configure('Subtitle.TLabel', font=('Segoe UI', 11), 
                       foreground='#7f8c8d')
        style.configure('Accent.TButton', font=('Segoe UI', 10, 'bold'),
                       background=accent_color, foreground='white')
        style.configure('Success.TButton', background=success_color)
        style.configure('Warning.TButton', background=warning_color)
        style.configure('Danger.TButton', background=danger_color)
        
        style.configure('Card.TFrame', background='white', 
                       relief='raised', borderwidth=1)
        style.configure('Status.TLabel', font=('Consolas', 9))
        
        # Map button colors
        style.map('Accent.TButton',
                 background=[('active', '#2980b9'), ('disabled', '#bdc3c7')])
    
    def setup_ui(self):
        """Setup the modern user interface"""
        
        # Main container with scrollbar
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Create canvas and scrollbar
        canvas = tk.Canvas(main_container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_container, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind mouse wheel for scrolling
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        # ===== HEADER =====
        header_frame = ttk.Frame(scrollable_frame, style='Card.TFrame')
        header_frame.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        ttk.Label(header_frame, text="⚡ Batch Merger Pro", 
                 style='Title.TLabel').pack(side=tk.LEFT, padx=15, pady=15)
        
        # Version badge
        version_label = ttk.Label(header_frame, text="v2.0", 
                                 font=('Segoe UI', 9, 'bold'),
                                 background='#3498db',
                                 foreground='white',
                                 padding=(8, 3))
        version_label.pack(side=tk.RIGHT, padx=15, pady=15)
        
        # ===== CONFIGURATION PANEL =====
        config_frame = ttk.LabelFrame(scrollable_frame, text="Configuration", padding=15)
        config_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Client info in grid
        client_frame = ttk.Frame(config_frame)
        client_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(client_frame, text="Client Name:", width=12, anchor='w').grid(row=0, column=0, sticky=tk.W)
        self.client_name_var = tk.StringVar(value=self.merger.config.client_name)
        ttk.Entry(client_frame, textvariable=self.client_name_var, width=25).grid(row=0, column=1, padx=(5, 20))
        
        ttk.Label(client_frame, text="Project Code:", width=12, anchor='w').grid(row=0, column=2, sticky=tk.W)
        self.project_code_var = tk.StringVar(value=self.merger.config.project_code)
        ttk.Entry(client_frame, textvariable=self.project_code_var, width=25).grid(row=0, column=3, padx=(5, 0))
        
        # Billing rate
        ttk.Label(client_frame, text="Rate ($/hr):", width=12, anchor='w').grid(row=1, column=0, sticky=tk.W, pady=(10, 0))
        self.billing_rate_var = tk.DoubleVar(value=100.0)
        ttk.Spinbox(client_frame, textvariable=self.billing_rate_var, 
                   from_=10, to=500, increment=10, width=23).grid(row=1, column=1, padx=(5, 20), pady=(10, 0))
        
        # Mode selection
        ttk.Label(client_frame, text="Merge Mode:", width=12, anchor='w').grid(row=1, column=2, sticky=tk.W, pady=(10, 0))
        self.mode_var = tk.StringVar(value="append")
        mode_combo = ttk.Combobox(client_frame, textvariable=self.mode_var, 
                                 values=["append", "prepend", "replace_section"], 
                                 state="readonly", width=22)
        mode_combo.grid(row=1, column=3, padx=(5, 0), pady=(10, 0))
        
        # Options grid
        options_frame = ttk.Frame(config_frame)
        options_frame.pack(fill=tk.X)
        
        # Column 1
        self.add_separator_var = tk.BooleanVar(value=self.merger.config.add_separator)
        ttk.Checkbutton(options_frame, text="Add separator", 
                       variable=self.add_separator_var).grid(row=0, column=0, sticky=tk.W, padx=(0, 20))
        
        self.preserve_original_var = tk.BooleanVar(value=self.merger.config.preserve_original)
        ttk.Checkbutton(options_frame, text="Preserve originals", 
                       variable=self.preserve_original_var).grid(row=1, column=0, sticky=tk.W, padx=(0, 20))
        
        # Column 2
        self.add_merge_info_var = tk.BooleanVar(value=self.merger.config.add_merge_info)
        ttk.Checkbutton(options_frame, text="Add merge info", 
                       variable=self.add_merge_info_var).grid(row=0, column=1, sticky=tk.W, padx=(0, 20))
        
        self.create_backup_var = tk.BooleanVar(value=self.merger.config.create_backup)
        ttk.Checkbutton(options_frame, text="Create backups", 
                       variable=self.create_backup_var).grid(row=1, column=1, sticky=tk.W, padx=(0, 20))
        
        # Column 3
        self.validate_checksum_var = tk.BooleanVar(value=self.merger.config.validate_checksum)
        ttk.Checkbutton(options_frame, text="Validate checksums", 
                       variable=self.validate_checksum_var).grid(row=0, column=2, sticky=tk.W)
        
        # ===== FILE SELECTION PANEL =====
        file_frame = ttk.LabelFrame(scrollable_frame, text="File Selection", padding=15)
        file_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Batch folder selection
        folder_row = ttk.Frame(file_frame)
        folder_row.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(folder_row, text="Batch Folder:", width=12, anchor='w').pack(side=tk.LEFT)
        self.batch_folder_var = tk.StringVar()
        ttk.Entry(folder_row, textvariable=self.batch_folder_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        ModernButton(folder_row, text="📁 Browse", 
                    command=self.select_batch_folder).pack(side=tk.LEFT)
        
        # Merge file selection
        merge_row = ttk.Frame(file_frame)
        merge_row.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(merge_row, text="File to Merge:", width=12, anchor='w').pack(side=tk.LEFT)
        self.merge_file_var = tk.StringVar()
        ttk.Entry(merge_row, textvariable=self.merge_file_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        ModernButton(merge_row, text="📄 Browse", 
                    command=self.select_merge_file).pack(side=tk.LEFT)
        
        # Output folder selection
        output_row = ttk.Frame(file_frame)
        output_row.pack(fill=tk.X)
        
        ttk.Label(output_row, text="Output Folder:", width=12, anchor='w').pack(side=tk.LEFT)
        self.output_folder_var = tk.StringVar()
        ttk.Entry(output_row, textvariable=self.output_folder_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 5))
        ModernButton(output_row, text="📂 Browse", 
                    command=self.select_output_folder).pack(side=tk.LEFT)
        
        # ===== PROGRESS PANEL =====
        progress_frame = ttk.LabelFrame(scrollable_frame, text="Progress", padding=15)
        progress_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, 
                                           maximum=100, mode='determinate')
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))
        
        # Status labels
        status_frame = ttk.Frame(progress_frame)
        status_frame.pack(fill=tk.X)
        
        self.status_label = ttk.Label(status_frame, text="Ready", 
                                     font=('Segoe UI', 10))
        self.status_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.file_count_label = ttk.Label(status_frame, text="Files: 0", 
                                         font=('Segoe UI', 10, 'bold'))
        self.file_count_label.pack(side=tk.RIGHT)
        
        # Progress text with scrollbar
        text_frame = ttk.Frame(progress_frame)
        text_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        self.status_text = scrolledtext.ScrolledText(
            text_frame, height=8, wrap=tk.WORD, font=('Consolas', 9)
        )
        self.status_text.pack(fill=tk.BOTH, expand=True)
        
        # Configure tags for colored text
        self.status_text.tag_config('success', foreground='#2ecc71')
        self.status_text.tag_config('error', foreground='#e74c3c')
        self.status_text.tag_config('info', foreground='#3498db')
        self.status_text.tag_config('warning', foreground='#f39c12')
        
        # ===== CONTROL PANEL =====
        control_frame = ttk.Frame(scrollable_frame)
        control_frame.pack(fill=tk.X, padx=20, pady=20)
        
        # Left side buttons
        left_buttons = ttk.Frame(control_frame)
        left_buttons.pack(side=tk.LEFT)
        
        ModernButton(left_buttons, text="⚡ Start Processing", 
                    command=self.start_processing,
                    width=20).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(left_buttons, text="⏸️ Pause", 
                  command=self.pause_processing).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(left_buttons, text="⏹️ Stop", 
                  command=self.stop_processing,
                  style='Danger.TButton').pack(side=tk.LEFT)
        
        # Right side buttons
        right_buttons = ttk.Frame(control_frame)
        right_buttons.pack(side=tk.RIGHT)
        
        ttk.Button(right_buttons, text="⚙️ Settings", 
                  command=self.open_settings).pack(side=tk.LEFT, padx=(0, 10))
        
        ModernButton(right_buttons, text="📊 Generate Report", 
                    command=self.generate_report).pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(right_buttons, text="❌ Exit", 
                  command=self.root.quit,
                  style='Danger.TButton').pack(side=tk.LEFT)
        
        # ===== STATISTICS PANEL =====
        stats_frame = ttk.LabelFrame(scrollable_frame, text="Statistics", padding=15)
        stats_frame.pack(fill=tk.X, padx=20, pady=(0, 20))
        
        # Stats grid
        stats_grid = ttk.Frame(stats_frame)
        stats_grid.pack(fill=tk.X)
        
        # Row 1
        ttk.Label(stats_grid, text="Elapsed Time:", font=('Segoe UI', 9)).grid(row=0, column=0, sticky=tk.W, padx=(0, 20))
        self.time_label = ttk.Label(stats_grid, text="00:00:00", font=('Segoe UI', 9, 'bold'), foreground='#3498db')
        self.time_label.grid(row=0, column=1, sticky=tk.W, padx=(0, 40))
        
        ttk.Label(stats_grid, text="Files Processed:", font=('Segoe UI', 9)).grid(row=0, column=2, sticky=tk.W, padx=(0, 20))
        self.files_label = ttk.Label(stats_grid, text="0", font=('Segoe UI', 9, 'bold'), foreground='#2ecc71')
        self.files_label.grid(row=0, column=3, sticky=tk.W, padx=(0, 40))
        
        # Row 2
        ttk.Label(stats_grid, text="Total Size:", font=('Segoe UI', 9)).grid(row=1, column=0, sticky=tk.W, padx=(0, 20), pady=(10, 0))
        self.size_label = ttk.Label(stats_grid, text="0 MB", font=('Segoe UI', 9, 'bold'))
        self.size_label.grid(row=1, column=1, sticky=tk.W, padx=(0, 40), pady=(10, 0))
        
        ttk.Label(stats_grid, text="Estimated Cost:", font=('Segoe UI', 9)).grid(row=1, column=2, sticky=tk.W, padx=(0, 20), pady=(10, 0))
        self.cost_label = ttk.Label(stats_grid, text="$0.00", font=('Segoe UI', 9, 'bold'), foreground='#e74c3c')
        self.cost_label.grid(row=1, column=3, sticky=tk.W, padx=(0, 40), pady=(10, 0))
    
    def select_batch_folder(self):
        """Select folder containing batch files"""
        folder = filedialog.askdirectory(
            title="Select folder with batch files",
            initialdir=Path.home()
        )
        if folder:
            self.batch_folder_var.set(folder)
            # Update status
            self.log_message(f"Selected batch folder: {folder}", 'info')
    
    def select_merge_file(self):
        """Select file to merge into batch files"""
        file = filedialog.askopenfilename(
            title="Select file to merge",
            initialdir=Path.home(),
            filetypes=[
                ("All supported files", "*.bat *.cmd *.ps1 *.sh *.py *.txt"),
                ("Batch files", "*.bat *.cmd"),
                ("Script files", "*.ps1 *.sh *.py"),
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )
        if file:
            self.merge_file_var.set(file)
            self.log_message(f"Selected merge file: {Path(file).name}", 'info')
    
    def select_output_folder(self):
        """Select output folder"""
        folder = filedialog.askdirectory(
            title="Select output folder",
            initialdir=Path.home()
        )
        if folder:
            self.output_folder_var.set(folder)
            self.log_message(f"Selected output folder: {folder}", 'info')
    
    def update_config_from_ui(self):
        """Update merger config from UI values"""
        self.merger.config = MergeConfig(
            client_name=self.client_name_var.get(),
            project_code=self.project_code_var.get(),
            add_separator=self.add_separator_var.get(),
            preserve_original=self.preserve_original_var.get(),
            add_merge_info=self.add_merge_info_var.get(),
            create_backup=self.create_backup_var.get(),
            validate_checksum=self.validate_checksum_var.get(),
            mode=ProcessingMode(self.mode_var.get())
        )
        self.merger.tracker.client_name = self.client_name_var.get()
        self.merger.tracker.project_code = self.project_code_var.get()
        self.merger.tracker.billing_rate = self.billing_rate_var.get()
    
    def log_message(self, message: str, tag: str = ''):
        """Log message to status text area with colored tags"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_text.insert(tk.END, f"[{timestamp}] {message}\n", tag)
        self.status_text.see(tk.END)
        self.root.update()
    
    def start_processing(self):
        """Start the batch processing in a separate thread"""
        if self.is_processing:
            messagebox.showwarning("Warning", "Processing is already in progress!")
            return
        
        # Update config from UI
        self.update_config_from_ui()
        
        # Validate inputs
        batch_folder = Path(self.batch_folder_var.get())
        merge_file = Path(self.merge_file_var.get())
        
        if not batch_folder.exists():
            messagebox.showerror("Error", "Please select a valid batch files folder")
            return
        
        if not merge_file.exists():
            messagebox.showerror("Error", "Please select a valid file to merge")
            return
        
        output_folder = None
        if self.output_folder_var.get():
            output_folder = Path(self.output_folder_var.get())
        
        # Clear previous logs
        self.status_text.delete(1.0, tk.END)
        self.progress_var.set(0)
        
        # Start processing in background thread
        self.is_processing = True
        self.log_message("Starting batch processing...", 'info')
        
        thread = threading.Thread(
            target=self.process_thread,
            args=(batch_folder, merge_file, output_folder),
            daemon=True
        )
        thread.start()
    
    def process_thread(self, batch_folder: Path, merge_file: Path, output_folder: Optional[Path]):
        """Background processing thread"""
        try:
            processed_files, results = self.merger.process_batch(
                batch_folder, merge_file, output_folder,
                progress_callback=self.update_progress
            )
            
            self.progress_queue.put(('complete', {
                'processed': len(processed_files),
                'errors': len(self.merger.error_log)
            }))
            
        except Exception as e:
            self.progress_queue.put(('error', str(e)))
    
    def update_progress(self, current: int, total: int, message: str):
        """Callback for progress updates from processing thread"""
        progress = (current / total) * 100
        self.progress_queue.put(('progress', (progress, current, total, message)))
    
    def monitor_progress(self):
        """Monitor progress queue and update UI"""
        try:
            while True:
                msg_type, data = self.progress_queue.get_nowait()
                
                if msg_type == 'progress':
                    progress, current, total, message = data
                    self.progress_var.set(progress)
                    self.status_label.config(text=message)
                    self.file_count_label.config(text=f"Files: {current}/{total}")
                    self.log_message(message, 'info')
                    
                elif msg_type == 'complete':
                    self.is_processing = False
                    self.progress_var.set(100)
                    self.status_label.config(text="Processing Complete!")
                    
                    processed = data['processed']
                    errors = data['errors']
                    
                    self.log_message(f"✅ Processing complete! {processed} files processed.", 'success')
                    if errors > 0:
                        self.log_message(f"⚠️  {errors} files had errors. Check error log.", 'warning')
                    
                    # Update statistics
                    self.update_statistics()
                    
                    messagebox.showinfo(
                        "Success",
                        f"Processing complete!\n\n"
                        f"Processed: {processed} files\n"
                        f"Errors: {errors} files\n\n"
                        f"Time spent: {self.merger.tracker.get_elapsed_time_formatted()}"
                    )
                    
                elif msg_type == 'error':
                    self.is_processing = False
                    error_msg = data
                    self.log_message(f"❌ Processing error: {error_msg}", 'error')
                    messagebox.showerror("Processing Error", error_msg)
                    
        except:
            pass
        
        # Schedule next check
        self.root.after(100, self.monitor_progress)
    
    def pause_processing(self):
        """Pause/resume time tracking"""
        if self.merger.tracker.paused:
            self.merger.tracker.resume()
            self.log_message("Time tracking resumed", 'info')
        else:
            self.merger.tracker.pause()
            self.log_message("Time tracking paused", 'warning')
    
    def stop_processing(self):
        """Stop processing (currently running operations will complete)"""
        if self.is_processing:
            if messagebox.askyesno("Stop Processing", 
                                 "Are you sure you want to stop processing?\n"
                                 "Currently running operations will complete."):
                self.is_processing = False
                self.log_message("Processing stopped by user", 'warning')
    
    def update_statistics(self):
        """Update statistics display"""
        report = self.merger.tracker.generate_report()
        
        self.time_label.config(text=report['total_time_formatted'])
        self.files_label.config(text=str(report['total_files_processed']))
        self.size_label.config(text=f"{report['total_size_processed_mb']} MB")
        self.cost_label.config(text=f"${report['estimated_cost']}")
    
    def generate_report(self):
        """Generate billing report"""
        if not self.merger.tracker.operations:
            messagebox.showwarning("Warning", "No operations recorded yet. Process some files first.")
            return
        
        # Create report dialog
        report_dialog = tk.Toplevel(self.root)
        report_dialog.title("Generate Report")
        report_dialog.geometry("400x300")
        report_dialog.transient(self.root)
        report_dialog.grab_set()
        
        ttk.Label(report_dialog, text="📊 Generate Billing Report", 
                 font=('Segoe UI', 12, 'bold')).pack(pady=20)
        
        # Format selection
        format_frame = ttk.LabelFrame(report_dialog, text="Report Format", padding=15)
        format_frame.pack(fill=tk.X, padx=20, pady=10)
        
        format_var = tk.StringVar(value="all")
        formats = [
            ("All Formats (JSON, Text, CSV, HTML)", "all"),
            ("JSON Only", "json"),
            ("Text Summary", "text"),
            ("CSV Data", "csv"),
            ("HTML Report", "html")
        ]
        
        for text, value in formats:
            ttk.Radiobutton(format_frame, text=text, variable=format_var, 
                           value=value).pack(anchor=tk.W, pady=2)
        
        # Buttons
        button_frame = ttk.Frame(report_dialog)
        button_frame.pack(pady=20)
        
        def generate():
            folder = filedialog.askdirectory(title="Select folder to save reports")
            if folder:
                try:
                    report_files = self.merger.tracker.save_report(Path(folder), format_var.get())
                    
                    self.log_message(f"Reports saved to: {folder}", 'success')
                    
                    # Show completion dialog with options
                    result_dialog = tk.Toplevel(report_dialog)
                    result_dialog.title("Reports Generated")
                    result_dialog.geometry("500x200")
                    
                    ttk.Label(result_dialog, text="✅ Reports Generated Successfully!", 
                             font=('Segoe UI', 11, 'bold')).pack(pady=20)
                    
                    ttk.Label(result_dialog, text=f"Saved {len(report_files)} file(s) to:").pack()
                    ttk.Label(result_dialog, text=folder, foreground='blue').pack()
                    
                    button_frame = ttk.Frame(result_dialog)
                    button_frame.pack(pady=20)
                    
                    def open_folder():
                        webbrowser.open(f"file://{folder}")
                    
                    ttk.Button(button_frame, text="📂 Open Folder", 
                              command=open_folder).pack(side=tk.LEFT, padx=5)
                    ttk.Button(button_frame, text="OK", 
                              command=lambda: [result_dialog.destroy(), report_dialog.destroy()]).pack(side=tk.LEFT, padx=5)
                    
                except Exception as e:
                    messagebox.showerror("Error", f"Failed to generate reports: {str(e)}")
        
        ttk.Button(button_frame, text="Generate", 
                  command=generate, style='Accent.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", 
                  command=report_dialog.destroy).pack(side=tk.LEFT, padx=5)
    
    def open_settings(self):
        """Open advanced settings dialog"""
        settings_dialog = tk.Toplevel(self.root)
        settings_dialog.title("Advanced Settings")
        settings_dialog.geometry("500x400")
        settings_dialog.transient(self.root)
        
        # Add settings content here
        ttk.Label(settings_dialog, text="Advanced Settings", 
                 font=('Segoe UI', 12, 'bold')).pack(pady=20)
        
        ttk.Label(settings_dialog, text="Additional settings coming soon...").pack()
        
        ttk.Button(settings_dialog, text="Close", 
                  command=settings_dialog.destroy).pack(pady=20)
    
    def run(self):
        """Run the GUI application"""
        self.root.mainloop()

# ============================
# COMMAND LINE INTERFACE
# ============================
def run_cli():
    """Run the program in command line mode"""
    parser = argparse.ArgumentParser(
        description='⚡ Batch File Merger Pro - Advanced file merging with time tracking',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Launch GUI interface
  python batch_merger.py --gui
  
  # Process files in CLI mode
  python batch_merger.py -b ./batch_files -m ./merge.txt -o ./output
  
  # With custom billing info
  python batch_merger.py -b ./batch -m ./config.txt --client "ABC Corp" --rate 150
  
  # Generate report only
  python batch_merger.py --report-only
  
  # Process with specific mode
  python batch_merger.py -b ./batch -m ./config.txt --mode prepend
        """
    )
    
    parser.add_argument('--batch-folder', '-b', help='Folder containing batch files')
    parser.add_argument('--merge-file', '-m', help='File to merge into batch files')
    parser.add_argument('--output-folder', '-o', help='Output folder (optional)')
    parser.add_argument('--config', '-c', help='Configuration file (JSON)')
    parser.add_argument('--client', help='Client name for billing')
    parser.add_argument('--project', help='Project code for billing')
    parser.add_argument('--rate', type=float, help='Billing rate per hour', default=100.0)
    parser.add_argument('--mode', choices=['append', 'prepend', 'replace_section'], 
                       default='append', help='Merge mode')
    parser.add_argument('--gui', action='store_true', help='Launch GUI interface')
    parser.add_argument('--report-only', action='store_true', help='Generate report only')
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose output')
    parser.add_argument('--dry-run', action='store_true', help='Simulate without actual changes')
    
    args = parser.parse_args()
    
    if args.gui:
        # Launch GUI
        print("🚀 Launching Batch Merger Pro GUI...")
        app = BatchMergerGUI()
        app.run()
        return
    
    # CLI mode
    merger = BatchFileMerger()
    
    # Load config if provided
    if args.config:
        try:
            with open(args.config, 'r') as f:
                config_data = json.load(f)
            # Convert dict to MergeConfig
            merger.config = MergeConfig(**config_data)
        except Exception as e:
            print(f"❌ Error loading config: {e}")
            return
    
    # Override config with command line arguments
    if args.client:
        merger.config.client_name = args.client
        merger.tracker.client_name = args.client
    
    if args.project:
        merger.config.project_code = args.project
        merger.tracker.project_code = args.project
    
    merger.tracker.billing_rate = args.rate
    merger.config.mode = ProcessingMode(args.mode)
    
    if args.report_only:
        # Generate report only
        if not merger.tracker.operations:
            print("ℹ️  No operations to report. Process some files first.")
            return
        
        report = merger.tracker.generate_report()
        print("\n" + "═" * 70)
        print("📊 BILLING REPORT SUMMARY".center(70))
        print("═" * 70)
        print(f"👤 Client:        {report['client_name']}")
        print(f"📁 Project:       {report['project_code']}")
        print(f"💰 Rate:          ${report['billing_rate']}/hour")
        print(f"⏱️  Total Time:    {report['total_time_formatted']}")
        print(f"📄 Files:         {report['total_files_processed']}")
        print(f"💾 Size:          {report['total_size_processed_mb']} MB")
        print(f"🧮 Billing Units: {report['billing_units']} (15-min increments)")
        print(f"💵 Estimated Cost: ${report['estimated_cost']}")
        print("═" * 70)
        
        if args.verbose and report['operations']:
            print("\n📝 Operations Details:")
            print("-" * 70)
            for op in report['operations']:
                print(f"  {op['timestamp'][11:19]} - {op['operation']} "
                      f"({op['file_count']} files, {TimeTracker._format_size(op['file_size'])})")
        
        # Save report
        report_dir = Path.cwd() / "reports"
        report_dir.mkdir(exist_ok=True)
        report_files = merger.tracker.save_report(report_dir, "all")
        
        print(f"\n✅ Reports saved to:")
        for report_file in report_files:
            print(f"   📄 {report_file}")
        
        return
    
    # Check for required arguments
    if not args.batch_folder or not args.merge_file:
        print("❌ Error: Both --batch-folder and --merge-file are required in CLI mode")
        print("💡 Use --gui for interactive mode or provide all required arguments")
        parser.print_help()
        return
    
    batch_folder = Path(args.batch_folder)
    merge_file = Path(args.merge_file)
    output_folder = Path(args.output_folder) if args.output_folder else None
    
    # Validate paths
    if not batch_folder.exists():
        print(f"❌ Error: Batch folder not found: {batch_folder}")
        return
    
    if not merge_file.exists():
        print(f"❌ Error: Merge file not found: {merge_file}")
        return
    
    # Start processing
    print("\n" + "═" * 70)
    print("⚡ BATCH MERGER PRO - Processing Started".center(70))
    print("═" * 70)
    print(f"📂 Batch folder:  {batch_folder}")
    print(f"📄 Merge file:    {merge_file.name}")
    if output_folder:
        print(f"📁 Output folder: {output_folder}")
    print(f"🔧 Mode:          {args.mode}")
    print(f"👤 Client:        {merger.config.client_name}")
    print(f"💰 Rate:          ${args.rate}/hour")
    print("─" * 70)
    
    if args.dry_run:
        print("⚠️  DRY RUN MODE - No files will be modified")
    
    start_time = time.time()
    
    try:
        # Get file list first
        batch_files = merger.get_batch_files(batch_folder)
        
        if not batch_files:
            print("❌ No batch files found in the specified folder")
            return
        
        print(f"📊 Found {len(batch_files)} files to process")
        print("─" * 70)
        
        if args.dry_run:
            print("📝 Files that would be processed:")
            for file in batch_files:
                print(f"   • {file.name}")
            print("\n✅ Dry run completed successfully")
            return
        
        # Process files
        processed = 0
        errors = 0
        
        for i, batch_file in enumerate(batch_files, 1):
            try:
                if args.verbose:
                    print(f"[{i}/{len(batch_files)}] Processing: {batch_file.name}")
                
                output_file, result_info = merger.merge_files(batch_file, merge_file, output_folder)
                processed += 1
                
                # Log operation
                merger.tracker.log_operation(
                    f"Merged {merge_file.name} into {batch_file.name}",
                    1,
                    batch_file.stat().st_size,
                    result_info
                )
                
                if args.verbose:
                    print(f"      → Created: {output_file.name}")
                
            except Exception as e:
                errors += 1
                print(f"❌ Error processing {batch_file.name}: {str(e)}")
                merger.tracker.log_operation(
                    f"Failed to merge {batch_file.name}",
                    0,
                    0,
                    {'error': str(e)}
                )
        
        # Generate report
        elapsed = merger.tracker.get_elapsed_time_formatted()
        report = merger.tracker.generate_report()
        
        print("\n" + "═" * 70)
        print("✅ PROCESSING COMPLETE!".center(70))
        print("═" * 70)
        print(f"📊 Processed:     {processed} files")
        if errors > 0:
            print(f"❌ Errors:        {errors} files")
        print(f"⏱️  Time:          {elapsed}")
        print(f"🧮 Billing Units: {report['billing_units']}")
        print(f"💵 Estimated Cost: ${report['estimated_cost']}")
        print("─" * 70)
        
        # Save report
        report_dir = output_folder if output_folder else batch_folder
        report_files = merger.tracker.save_report(report_dir, "all")
        
        print(f"\n📄 Reports saved:")
        for report_file in report_files:
            print(f"   • {report_file.name}")
        
        # Save error log if any errors
        if errors > 0:
            error_file = merger.save_error_log(report_dir)
            if error_file:
                print(f"   • {error_file.name}")
        
        print("═" * 70)
        print("🎉 All operations completed successfully!")
        
    except Exception as e:
        print(f"❌ Fatal error: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

# ============================
# MAIN ENTRY POINT
# ============================
if __name__ == "__main__":
    # ASCII Art Banner
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║   ╔═╗┬  ┬┌─┐┬ ┬  ╔╦╗┌─┐┌┬┐┌─┐┌─┐┬─┐  ╔═╗┬─┐┌─┐┌┬┐       ║
    ║   ╠═╝└┐┌┘├─┤└┬┘   ║║├┤ │││├─┘├┤ ├┬┘  ╠═╝├┬┘├┤  ││       ║
    ║   ╩   └┘ ┴ ┴ ┴   ═╩╝└─┘┴ ┴┴  └─┘┴└─  ╩  ┴└─└─┘─┴┘       ║
    ║                P R O   v 2 . 0                            ║
    ╚══════════════════════════════════════════════════════════╝
    """
    
    print(banner)
    print(f"⏰ Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("─" * 70)
    
    # If no arguments provided, show help
    if len(sys.argv) == 1:
        print("\n💡 Usage options:")
        print("  python batch_merger.py --gui              # 🖥️  Launch graphical interface")
        print("  python batch_merger.py --help             # ℹ️  Show command line help")
        print("\n🔧 Example CLI usage:")
        print("  python batch_merger.py -b ./batch_files -m ./merge.txt -o ./output")
        print("  python batch_merger.py -b ./batch -m ./config.txt --client \"ABC Corp\" --rate 150")
        print("\n🚀 Starting GUI in 3 seconds... (Press Ctrl+C to cancel)")
        
        try:
            for i in range(3, 0, -1):
                print(f"\r⏳ Launching in {i}...", end='')
                time.sleep(1)
            print("\r" + " " * 30 + "\r")  # Clear line
            
            # Launch GUI by default if no args
            app = BatchMergerGUI()
            app.run()
        except KeyboardInterrupt:
            print("\n\n❌ Operation cancelled by user.")
    else:
        # Run with command line arguments
        run_cli()

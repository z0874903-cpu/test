#!/usr/bin/env python3
"""
Batch File Merger with Time Tracking for Billing
Author: Assistant
Created: 2024-01-15
"""

import os
import sys
import time
import json
import shutil
import argparse
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# ============================
# TIME TRACKING MODULE
# ============================
class TimeTracker:
    """Track time spent on file processing for billing purposes"""
    
    def __init__(self, client_name: str = "Client", project_code: str = "PROJ001"):
        self.start_time = time.time()
        self.client_name = client_name
        self.project_code = project_code
        self.operations = []
        self.total_files = 0
        
    def log_operation(self, operation: str, file_count: int = 1):
        """Log a specific operation with timestamp"""
        self.operations.append({
            'timestamp': datetime.now().isoformat(),
            'operation': operation,
            'file_count': file_count
        })
        self.total_files += file_count
        
    def get_elapsed_time(self) -> float:
        """Get total elapsed time in seconds"""
        return time.time() - self.start_time
    
    def get_elapsed_time_formatted(self) -> str:
        """Get formatted elapsed time (HH:MM:SS)"""
        elapsed = self.get_elapsed_time()
        hours = int(elapsed // 3600)
        minutes = int((elapsed % 3600) // 60)
        seconds = int(elapsed % 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    
    def generate_report(self) -> Dict:
        """Generate billing report"""
        return {
            'client_name': self.client_name,
            'project_code': self.project_code,
            'start_time': datetime.fromtimestamp(self.start_time).isoformat(),
            'end_time': datetime.now().isoformat(),
            'total_time_seconds': self.get_elapsed_time(),
            'total_time_formatted': self.get_elapsed_time_formatted(),
            'total_files_processed': self.total_files,
            'operations': self.operations,
            'billing_units': self.calculate_billing_units()
        }
    
    def calculate_billing_units(self) -> float:
        """Calculate billing units (15-minute increments)"""
        total_minutes = self.get_elapsed_time() / 60
        # Round up to nearest 15-minute increment
        billing_units = (total_minutes + 14) // 15
        return billing_units
    
    def save_report(self, output_dir: Path):
        """Save billing report to JSON file"""
        report = self.generate_report()
        report_file = output_dir / f"billing_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        # Also create a simple text summary
        summary_file = output_dir / f"time_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(summary_file, 'w') as f:
            f.write("=" * 60 + "\n")
            f.write("BILLING TIME SUMMARY\n")
            f.write("=" * 60 + "\n")
            f.write(f"Client: {report['client_name']}\n")
            f.write(f"Project: {report['project_code']}\n")
            f.write(f"Start Time: {report['start_time']}\n")
            f.write(f"End Time: {report['end_time']}\n")
            f.write(f"Total Time: {report['total_time_formatted']}\n")
            f.write(f"Files Processed: {report['total_files_processed']}\n")
            f.write(f"Billing Units (15-min increments): {report['billing_units']}\n")
            f.write("-" * 60 + "\n")
            f.write("OPERATIONS LOG:\n")
            for op in report['operations']:
                f.write(f"  {op['timestamp']} - {op['operation']} ({op['file_count']} files)\n")
        
        return report_file, summary_file

# ============================
# BATCH FILE MERGER
# ============================
class BatchFileMerger:
    """Main class for merging batch files with customization options"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or self.get_default_config()
        self.tracker = TimeTracker(
            client_name=self.config.get('client_name', 'Client'),
            project_code=self.config.get('project_code', 'PROJ001')
        )
        self.processed_files = []
        
    @staticmethod
    def get_default_config() -> Dict:
        """Get default configuration"""
        return {
            'client_name': 'Client',
            'project_code': 'BATCH_MERGE_001',
            'add_separator': True,
            'separator_text': '\n' + '='*50 + '\n',
            'preserve_original': True,
            'output_suffix': '_merged',
            'create_backup': True,
            'backup_folder': 'backups',
            'encoding': 'utf-8',
            'add_timestamp': True,
            'add_merge_info': True
        }
    
    def select_folder_interactive(self) -> Optional[Path]:
        """Open folder selection dialog"""
        root = tk.Tk()
        root.withdraw()  # Hide main window
        
        folder_path = filedialog.askdirectory(
            title="Select folder containing batch files to merge"
        )
        
        if not folder_path:
            return None
            
        return Path(folder_path)
    
    def select_file_interactive(self) -> Optional[Path]:
        """Open file selection dialog"""
        root = tk.Tk()
        root.withdraw()
        
        file_path = filedialog.askopenfilename(
            title="Select file to merge into batch files",
            filetypes=[("All files", "*.*"), ("Batch files", "*.bat"), ("Text files", "*.txt")]
        )
        
        if not file_path:
            return None
            
        return Path(file_path)
    
    def get_batch_files(self, folder_path: Path) -> List[Path]:
        """Get list of batch files from folder"""
        if not folder_path.exists():
            raise FileNotFoundError(f"Folder not found: {folder_path}")
        
        # Common batch file extensions
        batch_extensions = {'.bat', '.cmd', '.ps1', '.sh', '.txt', '.py'}
        
        batch_files = []
        for ext in batch_extensions:
            batch_files.extend(folder_path.glob(f"*{ext}"))
        
        # Also include files without extensions that might be scripts
        batch_files.extend([f for f in folder_path.iterdir() if f.is_file() and '.' not in f.name])
        
        return sorted(set(batch_files))
    
    def merge_files(self, source_file: Path, merge_file: Path, output_dir: Optional[Path] = None) -> Path:
        """Merge content from merge_file into source_file"""
        
        if not source_file.exists():
            raise FileNotFoundError(f"Source file not found: {source_file}")
        
        if not merge_file.exists():
            raise FileNotFoundError(f"Merge file not found: {merge_file}")
        
        # Read source file content
        with open(source_file, 'r', encoding=self.config['encoding']) as f:
            source_content = f.read()
        
        # Read merge file content
        with open(merge_file, 'r', encoding=self.config['encoding']) as f:
            merge_content = f.read()
        
        # Prepare merged content
        merged_content = source_content
        
        if self.config['add_separator']:
            merged_content += self.config['separator_text']
        
        if self.config['add_merge_info']:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            merged_content += f"\n# Merged from: {merge_file.name}\n"
            merged_content += f"# Merge timestamp: {timestamp}\n"
        
        merged_content += merge_content
        
        # Determine output path
        if output_dir:
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"{source_file.stem}{self.config['output_suffix']}{source_file.suffix}"
        else:
            if self.config['preserve_original']:
                output_file = source_file.parent / f"{source_file.stem}{self.config['output_suffix']}{source_file.suffix}"
            else:
                output_file = source_file
        
        # Create backup if configured
        if self.config['create_backup'] and source_file.exists() and not self.config['preserve_original']:
            backup_dir = source_file.parent / self.config['backup_folder']
            backup_dir.mkdir(exist_ok=True)
            backup_file = backup_dir / f"{source_file.name}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(source_file, backup_file)
        
        # Write merged content
        with open(output_file, 'w', encoding=self.config['encoding']) as f:
            f.write(merged_content)
        
        return output_file
    
    def process_batch(self, batch_folder: Path, merge_file: Path, output_folder: Optional[Path] = None) -> List[Path]:
        """Process all batch files in the folder"""
        
        # Get batch files
        batch_files = self.get_batch_files(batch_folder)
        
        if not batch_files:
            raise ValueError(f"No batch files found in {batch_folder}")
        
        print(f"Found {len(batch_files)} batch files to process")
        print(f"Merging content from: {merge_file.name}")
        
        # Create output directory if specified
        if output_folder:
            output_folder.mkdir(parents=True, exist_ok=True)
        
        processed = []
        for i, batch_file in enumerate(batch_files, 1):
            try:
                output_file = self.merge_files(batch_file, merge_file, output_folder)
                processed.append(output_file)
                
                print(f"[{i}/{len(batch_files)}] Processed: {batch_file.name} -> {output_file.name}")
                
                # Log operation
                self.tracker.log_operation(f"Merged {merge_file.name} into {batch_file.name}")
                
            except Exception as e:
                print(f"Error processing {batch_file.name}: {str(e)}")
                self.tracker.log_operation(f"Failed to merge {batch_file.name}", 0)
        
        return processed
    
    def save_config(self, config_path: Path):
        """Save current configuration to file"""
        with open(config_path, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def load_config(self, config_path: Path) -> bool:
        """Load configuration from file"""
        try:
            with open(config_path, 'r') as f:
                loaded_config = json.load(f)
            self.config.update(loaded_config)
            return True
        except Exception as e:
            print(f"Error loading config: {e}")
            return False

# ============================
# GUI INTERFACE
# ============================
class BatchMergerGUI:
    """Graphical user interface for batch file merger"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Batch File Merger with Time Tracking")
        self.root.geometry("800x600")
        
        self.merger = BatchFileMerger()
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the user interface"""
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_frame, text="📁 Batch File Merger", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Configuration section
        config_frame = ttk.LabelFrame(main_frame, text="Configuration", padding="10")
        config_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 20))
        
        # Client info
        ttk.Label(config_frame, text="Client Name:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        self.client_name_var = tk.StringVar(value=self.merger.config['client_name'])
        ttk.Entry(config_frame, textvariable=self.client_name_var, width=30).grid(row=0, column=1, sticky=tk.W)
        
        ttk.Label(config_frame, text="Project Code:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        self.project_code_var = tk.StringVar(value=self.merger.config['project_code'])
        ttk.Entry(config_frame, textvariable=self.project_code_var, width=30).grid(row=1, column=1, sticky=tk.W, pady=(5, 0))
        
        # Options
        self.add_separator_var = tk.BooleanVar(value=self.merger.config['add_separator'])
        ttk.Checkbutton(config_frame, text="Add separator between files", 
                       variable=self.add_separator_var).grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(10, 0))
        
        self.preserve_original_var = tk.BooleanVar(value=self.merger.config['preserve_original'])
        ttk.Checkbutton(config_frame, text="Preserve original files", 
                       variable=self.preserve_original_var).grid(row=3, column=0, columnspan=2, sticky=tk.W)
        
        # Folder selection section
        folder_frame = ttk.LabelFrame(main_frame, text="File Selection", padding="10")
        folder_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 20))
        
        # Batch folder
        ttk.Label(folder_frame, text="Batch Files Folder:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        self.batch_folder_var = tk.StringVar()
        ttk.Entry(folder_frame, textvariable=self.batch_folder_var, width=50).grid(row=1, column=0, sticky=(tk.W, tk.E))
        ttk.Button(folder_frame, text="Browse...", command=self.select_batch_folder).grid(row=1, column=1, padx=(5, 0))
        
        # Merge file
        ttk.Label(folder_frame, text="File to Merge:").grid(row=2, column=0, sticky=tk.W, pady=(10, 5))
        self.merge_file_var = tk.StringVar()
        ttk.Entry(folder_frame, textvariable=self.merge_file_var, width=50).grid(row=3, column=0, sticky=(tk.W, tk.E))
        ttk.Button(folder_frame, text="Browse...", command=self.select_merge_file).grid(row=3, column=1, padx=(5, 0))
        
        # Output folder
        ttk.Label(folder_frame, text="Output Folder (optional):").grid(row=4, column=0, sticky=tk.W, pady=(10, 5))
        self.output_folder_var = tk.StringVar()
        ttk.Entry(folder_frame, textvariable=self.output_folder_var, width=50).grid(row=5, column=0, sticky=(tk.W, tk.E))
        ttk.Button(folder_frame, text="Browse...", command=self.select_output_folder).grid(row=5, column=1, padx=(5, 0))
        
        # Progress/Status
        status_frame = ttk.LabelFrame(main_frame, text="Status", padding="10")
        status_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 20))
        
        self.status_text = tk.Text(status_frame, height=10, width=70)
        self.status_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        scrollbar = ttk.Scrollbar(status_frame, orient=tk.VERTICAL, command=self.status_text.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.status_text['yscrollcommand'] = scrollbar.set
        
        # Control buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=3, pady=(0, 10))
        
        ttk.Button(button_frame, text="🚀 Start Merging", 
                  command=self.start_merging, style='Accent.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="💾 Save Config", 
                  command=self.save_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="📂 Load Config", 
                  command=self.load_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="📊 Generate Report", 
                  command=self.generate_report).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="❌ Exit", 
                  command=self.root.quit).pack(side=tk.LEFT, padx=5)
        
        # Time tracking display
        time_frame = ttk.Frame(main_frame)
        time_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E))
        
        self.time_label = ttk.Label(time_frame, text="Elapsed Time: 00:00:00", 
                                   font=('Arial', 10, 'bold'))
        self.time_label.pack(side=tk.LEFT, padx=(0, 20))
        
        self.files_label = ttk.Label(time_frame, text="Files Processed: 0")
        self.files_label.pack(side=tk.LEFT)
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        folder_frame.columnconfigure(0, weight=1)
        status_frame.columnconfigure(0, weight=1)
        status_frame.rowconfigure(0, weight=1)
    
    def select_batch_folder(self):
        """Select folder containing batch files"""
        folder = filedialog.askdirectory(title="Select folder with batch files")
        if folder:
            self.batch_folder_var.set(folder)
    
    def select_merge_file(self):
        """Select file to merge into batch files"""
        file = filedialog.askopenfilename(
            title="Select file to merge",
            filetypes=[("All files", "*.*"), ("Batch files", "*.bat"), ("Text files", "*.txt")]
        )
        if file:
            self.merge_file_var.set(file)
    
    def select_output_folder(self):
        """Select output folder"""
        folder = filedialog.askdirectory(title="Select output folder (optional)")
        if folder:
            self.output_folder_var.set(folder)
    
    def update_config_from_ui(self):
        """Update merger config from UI values"""
        self.merger.config.update({
            'client_name': self.client_name_var.get(),
            'project_code': self.project_code_var.get(),
            'add_separator': self.add_separator_var.get(),
            'preserve_original': self.preserve_original_var.get()
        })
        self.merger.tracker.client_name = self.client_name_var.get()
        self.merger.tracker.project_code = self.project_code_var.get()
    
    def log_status(self, message: str):
        """Log message to status text area"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.status_text.see(tk.END)
        self.root.update()
    
    def start_merging(self):
        """Start the batch merging process"""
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
        
        # Start processing
        try:
            self.log_status("Starting batch file merging...")
            self.log_status(f"Batch folder: {batch_folder}")
            self.log_status(f"Merge file: {merge_file}")
            
            processed_files = self.merger.process_batch(batch_folder, merge_file, output_folder)
            
            self.log_status(f"✅ Completed! Processed {len(processed_files)} files")
            
            # Update time display
            elapsed = self.merger.tracker.get_elapsed_time_formatted()
            self.time_label.config(text=f"Elapsed Time: {elapsed}")
            self.files_label.config(text=f"Files Processed: {len(processed_files)}")
            
            messagebox.showinfo("Success", 
                              f"Successfully processed {len(processed_files)} files!\n"
                              f"Time spent: {elapsed}")
            
        except Exception as e:
            self.log_status(f"❌ Error: {str(e)}")
            messagebox.showerror("Error", str(e))
    
    def save_config(self):
        """Save configuration to file"""
        self.update_config_from_ui()
        file_path = filedialog.asksaveasfilename(
            title="Save Configuration",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path:
            self.merger.save_config(Path(file_path))
            self.log_status(f"Configuration saved to: {file_path}")
    
    def load_config(self):
        """Load configuration from file"""
        file_path = filedialog.askopenfilename(
            title="Load Configuration",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if file_path and self.merger.load_config(Path(file_path)):
            # Update UI from loaded config
            self.client_name_var.set(self.merger.config.get('client_name', 'Client'))
            self.project_code_var.set(self.merger.config.get('project_code', 'PROJ001'))
            self.add_separator_var.set(self.merger.config.get('add_separator', True))
            self.preserve_original_var.set(self.merger.config.get('preserve_original', True))
            self.log_status(f"Configuration loaded from: {file_path}")
    
    def generate_report(self):
        """Generate billing report"""
        if not self.merger.tracker.operations:
            messagebox.showwarning("Warning", "No operations recorded yet. Process some files first.")
            return
        
        folder = filedialog.askdirectory(title="Select folder to save billing report")
        if folder:
            report_file, summary_file = self.merger.tracker.save_report(Path(folder))
            self.log_status(f"Billing report saved to: {report_file}")
            self.log_status(f"Time summary saved to: {summary_file}")
            messagebox.showinfo("Report Generated", 
                              f"Reports saved to:\n{report_file}\n{summary_file}")
    
    def run(self):
        """Run the GUI application"""
        self.root.mainloop()

# ============================
# COMMAND LINE INTERFACE
# ============================
def run_cli():
    """Run the program in command line mode"""
    parser = argparse.ArgumentParser(description='Batch File Merger with Time Tracking')
    parser.add_argument('--batch-folder', '-b', help='Folder containing batch files')
    parser.add_argument('--merge-file', '-m', help='File to merge into batch files')
    parser.add_argument('--output-folder', '-o', help='Output folder (optional)')
    parser.add_argument('--config', '-c', help='Configuration file (JSON)')
    parser.add_argument('--client', help='Client name for billing')
    parser.add_argument('--project', help='Project code for billing')
    parser.add_argument('--gui', action='store_true', help='Launch GUI interface')
    parser.add_argument('--report-only', action='store_true', help='Generate report only')
    
    args = parser.parse_args()
    
    if args.gui:
        # Launch GUI
        app = BatchMergerGUI()
        app.run()
        return
    
    # CLI mode
    merger = BatchFileMerger()
    
    # Load config if provided
    if args.config:
        merger.load_config(Path(args.config))
    
    # Override config with command line arguments
    if args.client:
        merger.config['client_name'] = args.client
        merger.tracker.client_name = args.client
    if args.project:
        merger.config['project_code'] = args.project
        merger.tracker.project_code = args.project
    
    if args.report_only:
        # Generate report only
        if not merger.tracker.operations:
            print("No operations to report. Process some files first.")
            return
        
        report = merger.tracker.generate_report()
        print("\n" + "="*60)
        print("BILLING REPORT SUMMARY")
        print("="*60)
        print(f"Client: {report['client_name']}")
        print(f"Project: {report['project_code']}")
        print(f"Total Time: {report['total_time_formatted']}")
        print(f"Files Processed: {report['total_files_processed']}")
        print(f"Billing Units: {report['billing_units']} (15-min increments)")
        print("="*60)
        
        # Save report
        report_dir = Path.cwd() / "reports"
        report_dir.mkdir(exist_ok=True)
        report_file, summary_file = merger.tracker.save_report(report_dir)
        print(f"\nDetailed report saved to: {report_file}")
        print(f"Summary saved to: {summary_file}")
        return
    
    # Check for required arguments
    if not args.batch_folder or not args.merge_file:
        print("Error: Both --batch-folder and --merge-file are required in CLI mode")
        print("Use --gui for interactive mode or provide all required arguments")
        parser.print_help()
        return
    
    batch_folder = Path(args.batch_folder)
    merge_file = Path(args.merge_file)
    output_folder = Path(args.output_folder) if args.output_folder else None
    
    # Start processing
    print("Starting batch file merger...")
    print(f"Batch folder: {batch_folder}")
    print(f"Merge file: {merge_file}")
    if output_folder:
        print(f"Output folder: {output_folder}")
    print("-" * 60)
    
    start_time = time.time()
    
    try:
        processed_files = merger.process_batch(batch_folder, merge_file, output_folder)
        
        print("\n" + "="*60)
        print(f"✅ PROCESSING COMPLETE!")
        print("="*60)
        print(f"Total files processed: {len(processed_files)}")
        
        # Generate report
        elapsed = merger.tracker.get_elapsed_time_formatted()
        print(f"Total time: {elapsed}")
        
        report = merger.tracker.generate_report()
        print(f"Billing units: {report['billing_units']} (15-min increments)")
        
        # Save report
        report_dir = output_folder if output_folder else batch_folder
        report_file, summary_file = merger.tracker.save_report(report_dir)
        print(f"\nBilling report saved to: {report_file}")
        print(f"Time summary saved to: {summary_file}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)

# ============================
# MAIN ENTRY POINT
# ============================
if __name__ == "__main__":
    print("="*60)
    print("Batch File Merger with Time Tracking")
    print("Created for billing purposes")
    print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*60)
    
    # If no arguments provided, show help
    if len(sys.argv) == 1:
        print("\nUsage options:")
        print("  python batch_merger.py --gui              # Launch graphical interface")
        print("  python batch_merger.py --help             # Show command line help")
        print("\nExample CLI usage:")
        print("  python batch_merger.py -b ./batch_files -m ./merge.txt -o ./output")
        print("\nStarting GUI in 3 seconds... (Ctrl+C to cancel)")
        
        try:
            time.sleep(3)
            # Launch GUI by default if no args
            app = BatchMergerGUI()
            app.run()
        except KeyboardInterrupt:
            print("\nOperation cancelled by user.")
    else:
        # Run with command line arguments
        run_cli()

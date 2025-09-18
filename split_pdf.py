import argparse
import json
import os
import re
import sys
from pathlib import Path
from tkinter import filedialog
import tkinter as tk
import gc
import importlib

# Clear any cached modules and force garbage collection
gc.collect()
if 'json' in sys.modules:
    importlib.reload(sys.modules['json'])

try:
    import PyPDF2
except ImportError:
    print("PyPDF2 not found. Installing...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "PyPDF2"])
    import PyPDF2


class PDFChapterExtractor:
    def __init__(self):
        self.pdf_path = None
        self.offset = 0
    
    def select_pdf_file(self):
        """Open file dialog to select PDF file"""
        print("Opening file dialog to select a PDF...")
        
        # Create a temporary root window for the file dialog
        root = tk.Tk()
        root.withdraw()  # Hide the main window
        
        filename = filedialog.askopenfilename(
            title="Select PDF File",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        
        root.destroy()  # Clean up the temporary window
        
        if filename:
            self.pdf_path = filename
            print(f'User selected: "{filename}"')
            return filename
        else:
            print("No file selected. Exiting.")
            sys.exit(1)
    
    def find_json_file(self, pdf_path):
        """Find the TOC.json file in the same directory as the script"""
        # Force absolute path resolution
        script_path = Path(__file__).resolve()
        script_dir = script_path.parent
        json_path = script_dir / "TOC.json"
        
        print(f'Script file: {script_path}')
        print(f'Script directory: {script_dir}')
        print(f'Looking for TOC file: "{json_path}"...', end=' ')
        
        # Double-check the file exists
        if json_path.exists() and json_path.is_file():
            print("Found.")
            print(f'TOC file size: {json_path.stat().st_size} bytes')
            return json_path
        else:
            print("Not found.")
            print(f"Error: TOC file 'TOC.json' does not exist in '{script_dir}'.")
            print(f"Please create a TOC.json file in the same directory as split_pdf.py.")
            # List files in the directory for debugging
            print(f"Files in script directory:")
            for f in script_dir.iterdir():
                print(f"  {f.name}")
            sys.exit(1)
    
    def load_toc_from_json(self, json_path):
        """Load table of contents from JSON file"""
        try:
            # Clear any file caches and force fresh read
            gc.collect()
            
            print(f"Loading TOC from: {json_path.resolve()}")
            # Force fresh file read without caching
            with open(json_path, 'r', encoding='utf-8') as f:
                toc_data = json.load(f)
            
            print(f"TOC contains {len(toc_data)} chapters")
            
            # Show first chapter for debugging
            if toc_data:
                first_chapter = toc_data[0]
                print(f"First chapter: '{first_chapter.get('title', 'N/A')}' (pages {first_chapter.get('start_page', 'N/A')}-{first_chapter.get('end_page', 'N/A')})")
            
            # Validate JSON structure
            if not isinstance(toc_data, list):
                raise ValueError("JSON file must contain a list of chapter objects")
            
            chapters = []
            for i, item in enumerate(toc_data, 1):
                if not isinstance(item, dict):
                    raise ValueError(f"Item {i}: Each chapter must be an object/dictionary")
                
                required_keys = ['title', 'start_page', 'end_page']
                for key in required_keys:
                    if key not in item:
                        raise ValueError(f"Item {i}: Missing required key '{key}'")
                
                title = item['title']
                start_page = item['start_page']
                end_page = item['end_page']
                
                # Validate data types
                if not isinstance(title, str):
                    raise ValueError(f"Item {i}: 'title' must be a string")
                if not isinstance(start_page, int) or not isinstance(end_page, int):
                    raise ValueError(f"Item {i}: 'start_page' and 'end_page' must be integers")
                
                # Validate page numbers
                if start_page < 1:
                    raise ValueError(f"Item {i}: 'start_page' must be positive, got {start_page}")
                if end_page < 1:
                    raise ValueError(f"Item {i}: 'end_page' must be positive, got {end_page}")
                if start_page > end_page:
                    raise ValueError(f"Item {i}: 'start_page' ({start_page}) cannot be greater than 'end_page' ({end_page})")
                
                chapters.append({
                    'title': title,
                    'start': start_page,
                    'end': end_page
                })
            
            return chapters
            
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON format in '{json_path}': {e}")
            sys.exit(1)
        except Exception as e:
            print(f"Error reading JSON file: {e}")
            sys.exit(1)
    
    def sanitize_filename(self, filename):
        """Remove or replace invalid characters for filename"""
        # Remove invalid characters
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)
        # Replace multiple spaces with single space
        filename = re.sub(r'\s+', ' ', filename)
        # Trim and limit length
        filename = filename.strip()[:100]
        return filename
    
    def save_toc_copy(self, json_path, output_dir, chapters_with_offset):
        """Save a copy of the TOC.json file with applied offset in the output directory"""
        try:
            # Create the TOC data with offset applied
            toc_with_offset = []
            for chapter in chapters_with_offset:
                toc_with_offset.append({
                    "title": chapter['title'],
                    "start_page": chapter['start'],
                    "end_page": chapter['end']
                })
            
            toc_copy_path = output_dir / "TOC.json"
            with open(toc_copy_path, 'w', encoding='utf-8') as f:
                json.dump(toc_with_offset, f, indent=2, ensure_ascii=False)
            print(f"TOC file (with offset applied) saved to: {toc_copy_path}")
        except Exception as e:
            print(f"Warning: Could not save TOC file: {e}")
    
    def process_pdf(self, pdf_path, offset=0):
        """Main function to split the PDF"""
        try:
            # Find and load JSON TOC file
            json_path = self.find_json_file(pdf_path)
            chapters = self.load_toc_from_json(json_path)
            
            if not chapters:
                print("Error: No chapters found in JSON file.")
                sys.exit(1)
            
            # Apply page offset
            if offset != 0:
                print(f"Applying page offset: {offset:+d}")
                for chapter in chapters:
                    chapter['start'] += offset
                    chapter['end'] += offset
            
            # Validate page numbers after offset
            for chapter in chapters:
                if chapter['start'] < 1:
                    print(f"Error: After applying offset, chapter '{chapter['title']}' has invalid start page: {chapter['start']}")
                    sys.exit(1)
            
            # Open and validate PDF file
            print("Opening PDF file...")
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                total_pages = len(pdf_reader.pages)
                print(f"PDF has {total_pages} pages.")
                
                # Validate page ranges
                for chapter in chapters:
                    if chapter['end'] > total_pages:
                        print(f"Error: Chapter '{chapter['title']}' end page ({chapter['end']}) exceeds PDF total pages ({total_pages})")
                        sys.exit(1)
                
                # Create output directory
                pdf_name = Path(pdf_path).stem
                output_dir = Path("output") / pdf_name
                output_dir.mkdir(parents=True, exist_ok=True)
                print(f"Creating output directory: {output_dir}")
                
                # Save a copy of TOC.json with offset applied in the output directory
                self.save_toc_copy(json_path, output_dir, chapters)
                
                # Split PDF into chapters
                for i, chapter in enumerate(chapters, 1):
                    print(f'- Extracting "{i:02d} - {chapter["title"]}.pdf" (pages {chapter["start"]}-{chapter["end"]})...', end=' ')
                    
                    # Create new PDF for this chapter
                    pdf_writer = PyPDF2.PdfWriter()
                    
                    # Add pages to the new PDF (convert to 0-based indexing)
                    for page_num in range(chapter['start'] - 1, chapter['end']):
                        pdf_writer.add_page(pdf_reader.pages[page_num])
                    
                    # Generate filename
                    safe_title = self.sanitize_filename(chapter['title'])
                    filename = f"{i:02d} - {safe_title}.pdf"
                    output_path = output_dir / filename
                    
                    # Write the new PDF
                    with open(output_path, 'wb') as output_file:
                        pdf_writer.write(output_file)
                    
                    print("Done.")
            
            print(f"\nProcess complete. All chapters saved in {output_dir}.")
            
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)


def main():
    # Clear caches at startup
    print("Clearing Python caches...")
    gc.collect()
    
    # Clear any potential file system caches
    sys.dont_write_bytecode = True
    
    parser = argparse.ArgumentParser(
        description="Extract PDF chapters based on JSON table of contents",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python split_pdf.py                          # Opens file dialog
  python split_pdf.py --offset -2              # Opens file dialog with offset
  python split_pdf.py "book.pdf"                # Direct file path
  python split_pdf.py "book.pdf" --offset 5     # Direct file path with offset

JSON file format:
  [
    {
      "title": "Introduction",
      "start_page": 1,
      "end_page": 15
    },
    {
      "title": "Getting Started",
      "start_page": 16,
      "end_page": 30
    }
  ]"""
    )
    
    parser.add_argument(
        'pdf_file',
        nargs='?',
        help='Path to the PDF file (optional - opens file dialog if not provided)'
    )
    
    parser.add_argument(
        '--offset',
        type=int,
        default=0,
        help='Page number offset to apply to all pages (default: 0)'
    )
    
    args = parser.parse_args()
    
    extractor = PDFChapterExtractor()
    
    # Determine PDF file path
    if args.pdf_file:
        # Direct path provided
        pdf_path = args.pdf_file
        if not os.path.exists(pdf_path):
            print(f"Error: PDF file '{pdf_path}' does not exist.")
            sys.exit(1)
        print(f'Using provided PDF file: "{pdf_path}"')
    else:
        # Open file dialog
        pdf_path = extractor.select_pdf_file()
    
    # Process the PDF
    extractor.process_pdf(pdf_path, args.offset)


if __name__ == "__main__":
    main()
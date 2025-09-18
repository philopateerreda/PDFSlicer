Of course. Here is a more concise version that retains all the essential information and code examples.

---

### **PDF Chapter Extractor (CLI)**

A Python command-line tool to split a PDF into chapter files based on a `TOC.json` configuration.

#### **Setup & Workflow**

1.  **Place `TOC.json`** in the same directory as `split_pdf.py`.
2.  **Edit `TOC.json`** with your chapter titles and page ranges.
3.  **Run the script** from your terminal against any PDF file. Chapters are extracted to an `output/[PDF_NAME]/` directory.

#### **Usage**

```bash
# Interactive Mode (opens a file selection dialog)
python split_pdf.py

# Direct File Path Mode
python split_pdf.py "path/to/your/book.pdf"

# Using a Page Offset (adds/subtracts from all page numbers)
python split_pdf.py "path/to/book.pdf" --offset 5
python split_pdf.py --offset -2
```

#### **`TOC.json` Format**

The file must be named `TOC.json` and placed next to the script. It requires an array of objects, each with a `title`, `start_page`, and `end_page`.

```json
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
]
```

#### **Page Offset (`--offset`)**

Use the `--offset` argument when the PDF's page numbers don't align with the book's printed page numbers (e.g., due to front matter like covers and indexes).

**Example:** If a book's "Chapter 1" (page 1 in your `TOC.json`) actually starts on page 5 of the PDF file, use an offset of `4`.

```bash
# This command treats "start_page: 1" in the JSON as PDF page 5 (1 + 4)
python split_pdf.py "book.pdf" --offset 4
```

#### **Output Structure**

An `output` directory is created, containing a sub-directory for the processed PDF. This includes the split chapter files and a copy of the `TOC.json` used for the extraction.

```
output/
└── book/
    ├── TOC.json
    ├── 01 - Introduction.pdf
    └── 02 - Getting Started.pdf
```

#### **Requirements**

*   Python 3.6+
*   PyPDF2 (automatically installed)
*   tkinter (usually included with Python)
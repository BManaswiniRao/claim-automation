"""Runs Microsoft Excel in its own process to save a .xlsx (all sheets) as PDF.

Started by pdf_convert.py with a time limit, like word_worker.py.

Usage: python -m claim_tools.excel_worker <input.xlsx> <output.pdf> <pid_file>
"""
import sys
from pathlib import Path


def main(xlsx_path, pdf_path, pid_file):
    import pythoncom
    import win32com.client
    import win32process

    pythoncom.CoInitialize()
    excel = win32com.client.DispatchEx("Excel.Application")
    try:
        excel.Visible = False
        excel.DisplayAlerts = False
        excel.AutomationSecurity = 3  # never run macros
        try:
            _, pid = win32process.GetWindowThreadProcessId(excel.Hwnd)
            Path(pid_file).write_text(str(pid))
        except Exception:
            pass
        book = excel.Workbooks.Open(xlsx_path, ReadOnly=True, AddToMru=False)
        book.ExportAsFixedFormat(0, pdf_path)  # 0 = PDF, whole workbook
        book.Close(False)
    finally:
        excel.Quit()
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    main(*sys.argv[1:4])

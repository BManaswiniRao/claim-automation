"""Runs Microsoft Word in its own process to save a .docx as PDF.

Started by pdf_convert.py with a time limit. If Word gets stuck (for example on a
hidden pop-up), the main app kills this process and the Word it started.

Usage: python -m claim_tools.word_worker <input.docx> <output.pdf> <pid_file>
"""
import sys
from pathlib import Path


def main(docx_path, pdf_path, pid_file):
    import pythoncom
    import win32com.client
    import win32process

    pythoncom.CoInitialize()
    word = win32com.client.DispatchEx("Word.Application")
    try:
        word.Visible = False
        word.DisplayAlerts = 0
        word.AutomationSecurity = 3  # never run macros
        doc = word.Documents.Open(docx_path, ConfirmConversions=False, ReadOnly=True,
                                  AddToRecentFiles=False, Visible=False, NoEncodingDialog=True)
        try:  # remember Word's process id so it can be stopped if it hangs later
            _, pid = win32process.GetWindowThreadProcessId(doc.ActiveWindow.Hwnd)
            Path(pid_file).write_text(str(pid))
        except Exception:
            pass
        doc.ExportAsFixedFormat(pdf_path, 17)  # 17 = PDF
        doc.Close(False)
    finally:
        word.Quit()
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    main(*sys.argv[1:4])

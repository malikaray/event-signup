
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

HEADERS = ["Name", "Email", "Phone", "Event", "Signed up"]

def build_workbook(rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Signups"

    ws.append(HEADERS)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2563EB")
        cell.alignment = Alignment(horizontal="center")

    for row in rows:
        ws.append(row)

    # Treat every value as plain text so a name like "=1+1" can't run as a formula
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = "s"

    for col, width in zip("ABCDE", [25, 32, 18, 25, 20]):
        ws.column_dimensions[col].width = width

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()

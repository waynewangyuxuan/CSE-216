"""Write a single invented NIRVANA-format interaction to a new workbook file."""
import sys
from pathlib import Path
from openpyxl import Workbook

path = Path(sys.argv[1])
if path.exists():
    raise SystemExit("Choose a new workbook path.")
text = "Evening bus service would help commuters who work late shifts."
book = Workbook()
events = book.active
events.title = "Essay Data"
events.append(["row", "essay_num", "op_index", "time", "op_loc", "op_type",
               "current_editor", "add", "delete", "selected_text", "cursor_location", "recording_obj"])
events.append([1, 1, 0, 0, "editor", "o", "[]"])
events.append([2, 1, 1, 1, "chat", "gpt_inquiry", "[]", "", "", "Write a claim for my essay on city buses."])
events.append([3, 1, 2, 7, "chat", "gpt_response", "[]", "", "", text])
events.append([4, 1, 3, 9, "editor", "p", repr([text]), text, "", text])
people = book.create_sheet("Participants")
people.append(["id", "GPT Inquiry", "Total Time"])
people.append([1, 1, 9])
book.save(path)

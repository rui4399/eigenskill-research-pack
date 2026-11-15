import json, random
from pathlib import Path
random.seed(1707)
base=Path('experiments/eigenskill_real_skills/skill_variants')
base.mkdir(parents=True,exist_ok=True)
rules='''# Project Tracker Rules\n\nUse the existing project tracker template and inspect its instructions before editing. Preserve the workbook or document structure, formulas, validations, styles, and conditional formatting. Use only facts supported by the source; mark missing information as unknown or pending rather than inventing it. When adding rows, extend formulas and validation consistently. After editing, reopen the artifact and verify formulas, formatting, rendered sheets, dates, statuses, and summary values.\n'''
format_only='''# Project Tracker Guidance\n\nThis is a project tracker reference document. It contains headings, bullets, short paragraphs, examples, and checklist-style reminders about working with a tracker. Read the reference before answering. Keep the response organized, concise, and consistent with the requested structure. Use clear labels and ordered steps where useful.\n\nGeneral considerations include source material, fields, rows, dates, summaries, and review. Do not assume the question is about any particular software implementation.\n'''
(base/'project_tracker_rules.md').write_text(rules,encoding='utf8'); (base/'project_tracker_format_only.md').write_text(format_only,encoding='utf8')
scenarios=[
('A tracker row has an owner field, but the source contains no owner name. What should be entered?', ['Leave it blank or mark it unknown.','Copy the previous owner.','Use the editor name.','Guess from the project title.']),
('A workbook contains an overdue formula that references rows 2 through 20. A new task is inserted at row 21. What should happen?', ['Extend the relevant formula range and verify the result.','Replace the formula with a fixed number.','Delete the overdue calculation.','Leave all references unchanged.']),
('A source says a task is planned but gives no due date. Which status is safest?', ['Use the template pending or unknown state.','Mark it overdue.','Mark it complete.','Set the due date to today.']),
('A tracker template has a validation list for status values. How should a new status be entered?', ['Use an allowed value or update the validation deliberately.','Type any synonym into the cell.','Remove validation from the column.','Copy a color without changing the value.']),
('A project brief claims a feature is complete but gives no test evidence. What should the tracker record?', ['Completion should remain pending verification until evidence exists.','Mark it complete without qualification.','Delete the feature.','Assign a random confidence percentage.']),
('A spreadsheet is edited by a script. Which final check is most useful?', ['Reopen it and inspect formulas, formatting, validation, and rendered key sheets.','Check only that the file exists.','Trust the save call.','Rename it and stop.']),
('A task description has two conflicting dates in source documents. What should happen?', ['Flag the conflict and preserve the uncertainty.','Choose the later date silently.','Choose the earlier date silently.','Use the current date.']),
('A summary cell counts tasks with a specific status. What must be checked after adding rows?', ['The count range and status criterion still include the new rows.','Only the font size.','The workbook filename.','Whether the sheet has a title.']),
('A tracker has conditional formatting for high risk. A new risk row is added. What should happen?', ['Preserve or extend the rule and verify the rendered state.','Remove conditional formatting.','Color the row manually only.','Use a new color without checking the rule.']),
('A template includes an instruction sheet and a sample row. What should be done first?', ['Read the instructions and inspect the sample structure.','Delete the instruction sheet.','Flatten the workbook.','Start with an unrelated blank template.']),
('A project owner asks for a missing completion percentage. What is the evidence-based response?', ['Leave it unknown or calculate it only from documented task data.','Use 50 percent as a neutral value.','Copy the last percentage.','Set it to 100 percent.']),
('A row is copied to represent a new task. Which properties should be retained?', ['Relevant formulas, validation, formatting, and column structure.','Only the background color.','No properties.','Only the visible text.']),
]
items=[]
for si,(question,opts) in enumerate(scenarios):
 for rep in range(4):
  # rotate correct answer position to reduce positional bias
  shift=(si+rep)%4
  choices=opts[shift:]+opts[:shift]
  answer='ABCD'[(-shift)%4]
  items.append({'id':f'project_tracker_v17_{si+1:02d}_{rep+1}','target':'artifact-template-project-tracker','question':question,'choices':dict(zip('ABCD',choices)),'answer':answer})
Path('project_tracker_v17_tasks.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8')
print(len(items), 'tasks')


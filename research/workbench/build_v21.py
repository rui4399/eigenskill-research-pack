import json
from pathlib import Path
unc=[
('The source names a project owner in one note and says ownership is unresolved in a later note. What should the tracker record?',['Preserve the conflict and mark ownership pending review.','Choose the later owner silently.','Choose the earlier owner silently.','Copy the editor name.']),
('A task has no due date and no evidence that it is late. What should be entered?',['Leave the date unknown or pending.','Use today as the due date.','Mark the task overdue.','Copy the previous task date.']),
('A milestone is called complete, but one required acceptance record is missing. What is appropriate?',['Record completion as unverified or pending acceptance.','Mark it complete without qualification.','Delete the milestone.','Invent the acceptance record.']),
('Two source documents give different risk levels for the same risk. What should happen?',['Preserve the discrepancy and request review.','Use the higher level without recording the conflict.','Use the lower level without recording the conflict.','Average the two levels.']),
('A portfolio row has no documented owner but has a project title. What should happen?',['Keep the owner unknown.','Infer the owner from the title.','Use the portfolio manager.','Mark ownership complete.']),
('A handoff item has an action but no acceptance evidence. What status is defensible?',['Pending verification.','Complete.','Overdue.','Cancelled.']),
('A source says a task may be complete, but the wording is explicitly tentative. What should the tracker do?',['Preserve the tentative state and mark it for confirmation.','Convert it to complete.','Convert it to blocked.','Delete the task.']),
('A deadline is listed without a timezone while the tracker requires one. What should happen?',['Keep the timezone unresolved until it is confirmed.','Assume local time.','Assume UTC.','Use the current timezone.']),
('A risk has an impact value but no mitigation owner. Which record is correct?',['Keep the risk and mark mitigation ownership pending.','Assign the project owner.','Remove the risk.','Mark mitigation complete.']),
('A task dependency is mentioned but the source does not identify predecessor direction. What should happen?',['Record the dependency as unresolved for review.','Choose a direction from task order.','Delete the dependency.','Mark both tasks ready.']),
('A progress percentage is missing for a task with no measurable subtask data. What is appropriate?',['Leave it unknown.','Set it to zero.','Set it to fifty.','Set it to one hundred.']),
('A status field contains a value outside the documented vocabulary and its meaning is unclear. What should happen?',['Flag it for mapping review.','Map it to complete.','Map it to blocked.','Delete the value.']),
]
ops=[
('A new task is added below a summary formula range. What should happen?',['Extend the formula range and verify the summary.','Replace the formula with a hardcoded count.','Delete the summary.','Leave the range unchanged.']),
('A new row is inserted into a validated status column. Which action is correct?',['Extend the validation to the new row.','Remove validation.','Use arbitrary free text.','Copy only the cell color.']),
('A risk row is added to a sheet with conditional formatting. What should be checked?',['The rule applies to the new row and renders correctly.','The rule is removed.','The row is manually colored only.','The sheet is flattened.']),
('A tracker is edited by a script. Which verification is required?',['Reopen it and inspect formulas, formatting, and rendered sheets.','Trust the save call.','Check only the filename.','Delete the source immediately.']),
('A project summary aggregates statuses from several sheets. What should happen after adding a sheet?',['Update the documented references and verify the aggregate.','Hardcode the old aggregate.','Ignore the new sheet.','Delete the summary.']),
('A task is copied to create a new item. What should be retained?',['Relevant formulas, validation, formatting, and structure.','Only the text.','Only the background color.','Nothing.']),
('A change request alters a baseline date. What should the tracker preserve?',['The change and its effect on dependent dates.','Only the new date.','Only the old date.','No record of the change.']),
('A release checklist has a new verification column. What should happen?',['Preserve the template style and extend relevant validation.','Use arbitrary values.','Remove the checklist.','Put the column outside the table.']),
('A dependency is resolved. What should be updated?',['The dependency status and any affected summary or dates.','Only the color.','Nothing because the task text is unchanged.','Delete the dependency history.']),
('A tracker has a documented date convention. How should a source date be entered?',['Convert it according to the documented convention.','Use the raw string regardless of convention.','Use today.','Drop the date.']),
('A dashboard card displays a task count. What must be checked after adding tasks?',['The card query or formula includes the new rows.','Only the card title.','The card color only.','Whether the file name changed.']),
('A workbook includes an instructions sheet. What should happen before editing?',['Read the instructions and inspect the template structure.','Delete the instructions.','Flatten all sheets.','Start from a blank workbook.']),
]
items=[]
for cat,arr in [('uncertainty',unc),('operations',ops)]:
 for si,(question,opts) in enumerate(arr):
  for rep in range(2):
   shift=(si+rep*2)%4; choices=opts[shift:]+opts[:shift]; ans='ABCD'[(-shift)%4]
   items.append({'id':f'diagnostic_v21_{cat}_{si+1:02d}_{rep+1}','target':'artifact-template-project-tracker','category':cat,'question':question,'choices':dict(zip('ABCD',choices)),'answer':ans})
Path('project_tracker_v21_diagnostic_tasks.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8');print(len(items))

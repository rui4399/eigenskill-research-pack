import json
from pathlib import Path
unc=[
('A planning note says the launch owner is “to be decided.” How should the tracker encode it?',['Use a pending owner state and preserve the note.','Assign the team lead.','Assign the document author.','Mark the launch owner complete.']),
('A source contains an estimated date but does not say whether it is approved. What should be recorded?',['Keep the date marked estimated or pending approval.','Convert it to a committed date.','Discard the date.','Use the current date.']),
('A task is described as “probably done,” with no evidence link. What is the correct status?',['Pending verification.','Complete.','Cancelled.','Overdue.']),
('A risk is called high in one source and medium in another. What should the tracker do?',['Preserve the disagreement and request a resolution.','Choose high silently.','Choose medium silently.','Average the labels.']),
('A project card has no documented delivery owner. What should the owner field contain?',['Unknown or pending review.','The last editor.','The project sponsor inferred from the title.','The first person mentioned.']),
('A retrospective action has no owner and no deadline. How should it be represented?',['Keep the action open with missing fields marked pending.','Mark it complete.','Assign the retrospective facilitator.','Delete it.']),
('A source says a dependency may exist but does not identify the linked task. What is appropriate?',['Record an unresolved dependency for review.','Choose the nearest task.','Remove the note.','Mark all tasks blocked.']),
('A task has a percentage in a draft note but no approved measurement. What should happen?',['Keep the percentage provisional or unknown.','Use it as the final percentage.','Round it to one hundred.','Set it to zero.']),
('A release check is described as complete but the verification artifact is absent. What status is appropriate?',['Unverified or pending evidence.','Complete.','Failed.','Deleted.']),
('A date appears without a timezone and could map to two calendar days. What should happen?',['Flag the timezone ambiguity.','Assume the local timezone.','Assume UTC.','Select the earlier day.']),
('A status value is not in the documented vocabulary and its meaning is unclear. What is correct?',['Keep it for review and do not silently map it.','Map it to done.','Map it to blocked.','Delete the row.']),
('Two notes disagree about whether a milestone is approved. What should be recorded?',['Preserve the conflict and mark approval unresolved.','Use the newest note without recording conflict.','Mark approved.','Mark rejected.']),
]
ops=[
('A new task is inserted into a table with a total count formula. What must be done?',['Extend the formula range and verify the total.','Hardcode the new total.','Delete the total.','Leave the old range.']),
('A new project row is added to a sheet with status validation. What is required?',['Copy or extend the validation rule.','Allow arbitrary status text.','Remove the validation.','Copy only the fill color.']),
('A conditional risk rule covers rows 2–20 and a row 21 is added. What should be checked?',['Extend the rule and inspect the rendered row.','Remove the rule.','Color row 21 manually only.','Ignore the new row.']),
('A script edits the tracker file. Which verification is required before delivery?',['Reopen the file and inspect formulas, validation, formatting, and rendering.','Trust that the script exited successfully.','Check only the output path.','Delete the original.']),
('A summary formula references a fixed sheet list and a new sheet is added. What should happen?',['Update the reference and verify the summary.','Ignore the new sheet.','Replace the summary with text.','Delete the formula.']),
('A new row is copied from an existing task. What should be retained?',['The applicable structure, formulas, validation, and formatting.','Only the task name.','Only the color.','Nothing.']),
('A change request moves a milestone. What should be updated?',['The milestone date and dependent dates or summaries.','Only the visible milestone text.','Only the old date.','No dependent fields.']),
('A checklist gains a new required evidence field. What is the correct edit?',['Add it within the existing structure and preserve validation and style.','Put it outside the table.','Use arbitrary formatting.','Delete the checklist.']),
('A resolved dependency changes a task schedule. What should happen?',['Update the dependency state and affected schedule fields.','Change only its color.','Delete the dependency record.','Leave the schedule unchanged.']),
('A source date is in a different convention from the tracker. What should be done?',['Convert it using the documented date convention.','Copy the raw string blindly.','Use today.','Drop the date.']),
('A summary card counts tasks from a table. What must be checked after adding rows?',['The query or formula includes the added rows.','Only the card heading.','Only the card color.','Whether the workbook was renamed.']),
('A template has a sample and an instructions sheet. What is the first action?',['Inspect both before editing the artifact.','Delete both.','Flatten the workbook.','Create a new blank file.']),
]
items=[]
for cat,arr in [('uncertainty',unc),('operations',ops)]:
 for si,(question,opts) in enumerate(arr):
  for rep in range(2):
   shift=(si*2+rep)%4;items.append({'id':f'diagnostic_v23_{cat}_{si+1:02d}_{rep+1}','target':'artifact-template-project-tracker','category':cat,'question':question,'choices':dict(zip('ABCD',opts[shift:]+opts[:shift])),'answer':'ABCD'[(-shift)%4]})
Path('project_tracker_v23_diagnostic_tasks.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8');print(len(items))

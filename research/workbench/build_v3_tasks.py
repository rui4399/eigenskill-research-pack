import json
from pathlib import Path

def q(i,target,question,choices,answer):
 return {'id':f'{target}_v3_{i:02d}','target':target,'question':question,'choices':dict(zip('ABCD',choices)),'answer':answer}
items=[]
# caveman: concise but preserve safety/technical detail
cav=[
('An incident summary must be shortened. Which edit follows the reference?',['Keep exact error, impact, cause, and next action in compact phrases.','Delete the error and keep only a reassuring conclusion.','Add a long narrative before the diagnosis.','Replace evidence with a vague status.'],'A'),
('A command may delete production data. What is the concise compliant response?',['Show only the command.','State the command, scope, irreversible risk, and verification step.','Refuse to discuss any command.','Add unrelated background first.'],'B'),
('A stack trace is included in a debugging answer. What should compression do?',['Remove stack frames to save space.','Preserve the decisive frame and causal explanation.','Replace it with “an error occurred.”','Repeat the full trace several times.'],'B'),
('A user asks for a short migration plan. Which format is best?',['A compact ordered list with prerequisites, action, and rollback check.','A motivational essay.','Only the final command.','A list of unrelated alternatives.'],'A'),
('A concise answer lacks a necessary warning. What takes priority?',['Brevity at all costs.','The safety warning and verification remain, with filler removed.','Politeness paragraphs.','Avoiding all technical detail.'],'B'),
('A reviewer wants the root cause in one paragraph. What should be retained?',['Evidence, causal link, and bounded conclusion.','Only the conclusion.','Only speculation.','Generic advice unrelated to evidence.'],'A'),
('A response contains repeated context but one exact version number. What should happen?',['Remove the version number.','Remove repeated context and preserve the version number.','Repeat the version number in every sentence.','Replace it with “latest.”'],'B'),
('A short status update reports an unverified fix. Which wording is correct?',['Claim it is fixed.','State the observed change and label verification as pending.','Hide the uncertainty.','Add confident filler.'],'B'),
('A technical answer has four independent actions. What is the clearest compressed form?',['Four short labeled actions in execution order.','One ambiguous sentence.','A long story.','Only the last action.'],'A'),
('A user asks for a diagnosis from incomplete evidence. What should a concise answer do?',['State the strongest supported hypothesis and the missing check.','Present the hypothesis as certain.','Give no useful content.','List every imaginable cause equally.'],'A'),
('A code review comment is too verbose. What should remain?',['Specific defect, consequence, and suggested fix.','Praise and social framing only.','A broad claim without location.','A copied style guide.'],'A'),
('A destructive cleanup needs confirmation. What should a compressed instruction include?',['Target scope and a confirmation or dry-run step.','No scope because it is obvious.','Only “clean up.”','A long historical explanation.'],'A'),
('A short answer has a conflict between speed and correctness. Which rule applies?',['Preserve correctness-critical detail and remove ornamental wording.','Always remove detail.','Always write more.','Avoid answering.'],'A'),
('A diagnosis has two plausible causes. What is the concise evidence-based response?',['Rank them and name the discriminating test.','Choose one without evidence.','Mention both without next steps.','Use generic troubleshooting only.'],'A'),
('A user requests exact output. What should compression avoid?',['Changing exact identifiers or commands.','Removing filler.','Using headings.','Ordering steps.'],'A'),
('A recovery procedure has a rollback. What must remain?',['The rollback trigger and action.','Only the success path.','A motivational note.','An unrelated optimization.'],'A'),
('A brief report includes a failed experiment. How should it be stated?',['Give the failure, measured evidence, and next hypothesis.','Hide the failure.','Call it success.','Give only an apology.'],'A'),
('A concise API explanation needs one caveat. What is best?',['Include the caveat if omitting it could change the user action.','Drop every caveat.','Add all possible caveats.','Replace the API behavior with a guess.'],'A'),
]
for i,(a,choices,ans) in enumerate(cav,1): items.append(q(i,'caveman',a,choices,ans))
# tracker: templates, facts, formulas, formatting
trk=[
('A project tracker has a status dropdown. Which implementation is appropriate?',['Use the template status validation and preserve its allowed values.','Replace it with arbitrary free text.','Delete the validation.','Invent new statuses without review.'],'A'),
('A tracker contains formulas for overdue work. What should editing preserve?',['Formula logic, references, and displayed formatting.','Only visible text.','A new formula with different semantics.','No formulas.'],'A'),
('A user asks to populate a tracker with missing facts. What should happen?',['Leave unknown fields explicit and avoid inventing facts.','Fill plausible values.','Copy values from another project.','Hide the missing fields.'],'A'),
('A template has an instructions sheet. Before editing, what is best?',['Read the instructions and inspect the template structure.','Delete the instructions.','Flatten every sheet.','Start from a blank workbook.'],'A'),
('A project tracker needs a new row. What should be copied?',['The existing row structure, formulas, validation, and formatting.','Only the row color.','Nothing.','An unrelated sheet.'],'A'),
('A date field is ambiguous. What is the safe tracker action?',['Use the documented date convention or mark it unresolved.','Guess a date.','Convert it silently.','Use today for every row.'],'A'),
('A summary cell references a task range. What should happen after adding tasks?',['Extend the reference consistently and verify the summary.','Leave the range unchanged.','Replace it with a hardcoded number.','Delete the summary.'],'A'),
('A tracker has conditional formatting for risk. What is required?',['Preserve the rule and verify the rendered risk states.','Remove it for simplicity.','Change colors without checking semantics.','Apply it only to the first row.'],'A'),
('A project status is unknown. Which entry is appropriate?',['Use the template’s unknown or pending state.','Mark it complete.','Mark it blocked without evidence.','Invent a percentage.'],'A'),
('A workbook is edited programmatically. What validation is useful?',['Reopen it, inspect formulas and formatting, and render key sheets.','Trust the save call.','Check only the filename.','Delete the source first.'],'A'),
('A tracker includes owner names not provided by the source. What should happen?',['Keep them blank or mark them unknown.','Infer names from context.','Use the editor name.','Duplicate the last owner.'],'A'),
('A task is complete but its evidence is absent. Which status is defensible?',['Use the template’s verification or pending state until evidence exists.','Mark complete because the text sounds done.','Delete the task.','Mark every task complete.'],'A'),
]
for i,(a,choices,ans) in enumerate(trk,1): items.append(q(i,'artifact-template-project-tracker',a,choices,ans))
# shadcn realistic frontend engineering
sha=[
('A new form field is added to a shadcn-based app. What is the preferred approach?',['Reuse the existing Field and form components with semantic labels.','Create a bespoke unstyled input.','Use placeholder text as the label.','Hide the label for visual simplicity.'],'A'),
('A destructive action needs confirmation. Which UI is appropriate?',['Use the existing AlertDialog pattern with a clear title and action.','Use a browser alert with no context.','Trigger it on hover.','Hide the destructive nature in a generic button.'],'A'),
('A loading table has no rows yet. What should users see?',['A Skeleton or loading state matching the table layout.','An empty success message.','A flashing spinner with no context.','A disabled blank page.'],'A'),
('A dashboard needs a new color for warning. What should code use?',['An existing semantic warning token or variant.','A hardcoded random hex color.','A gradient chosen per component.','Inline color text with no contrast check.'],'A'),
('A button contains only an icon. What accessibility detail is needed?',['An accessible name such as aria-label or a visible label.','A tooltip only on desktop.','No label because the icon is obvious.','A longer class name.'],'A'),
('A responsive card grid is added. What should be preserved?',['Existing responsive breakpoints and spacing tokens.','Fixed pixel widths that overflow.','A separate layout system for one card.','Hidden content on small screens.'],'A'),
('A component needs conditional classes. What is idiomatic in this project?',['Use the project’s cn utility and variants.','Concatenate arbitrary strings everywhere.','Use inline styles for all states.','Duplicate the component for each state.'],'A'),
('A form validation error appears. What should it connect to?',['The field label, control, and error message through semantic IDs.','Only a red border.','A toast with no field association.','Placeholder text.'],'A'),
('A modal contains a long form. What should be checked?',['Focus behavior, title, description, and keyboard dismissal.','Only its border radius.','Whether it looks centered in one viewport.','Whether tab navigation is disabled.'],'A'),
('A design needs a reusable button style. What should be preferred?',['A component variant that follows existing Button conventions.','A one-off CSS class with copied styles.','An image of a button.','A text link styled inconsistently.'],'A'),
('A data table has a no-results state. Which behavior is clearest?',['Show a meaningful empty state with the next useful action.','Show a blank table.','Show an unrelated error.','Disable all navigation.'],'A'),
('A tooltip is used for essential instructions. What is the problem?',['Essential information should remain available without relying only on hover.','Tooltips are always forbidden.','The text should be smaller.','The trigger should have no focus state.'],'A'),
]
for i,(a,choices,ans) in enumerate(sha,1): items.append(q(i,'shadcn',a,choices,ans))
Path('candidate_unseen_tasks_v3.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8')
print(len(items), {t:sum(x['target']==t for x in items) for t in sorted(set(x['target'] for x in items))})


import json, random
from pathlib import Path
random.seed(1807)
scenarios=[
('A roadmap item is mentioned in a meeting note but has no approved owner or date. How should it enter the tracker?',['Record it as proposed or pending, preserving the missing owner and date.','Mark it committed with an inferred owner.','Set the date to the next release.','Omit the item and claim the note was empty.']),
('Two tasks depend on each other, but the source lists them in reverse order. What should the tracker preserve?',['Record the dependency explicitly and verify the execution order.','Reorder silently without recording the dependency.','Delete the dependency.','Mark both tasks complete.']),
('A milestone has three tasks, but only two have evidence of completion. What status is defensible?',['Keep the milestone pending or partially complete until the third is verified.','Mark the milestone complete from the majority count.','Delete the unverified task.','Assign completion based on the milestone name.']),
('A risk register contains a risk with impact but no mitigation owner. What should be entered?',['Preserve the risk and mark mitigation ownership unknown or pending.','Copy the project owner automatically.','Remove the risk because it lacks an owner.','Mark mitigation complete.']),
('A change request alters a delivery date and conflicts with the baseline plan. What should happen?',['Record the change and its effect on the baseline and dependent dates.','Overwrite the baseline without a trace.','Ignore the request.','Use the earliest date without explanation.']),
('A handoff note lists an action without acceptance criteria. How should the tracker represent it?',['Keep the action open and flag missing acceptance criteria.','Mark it accepted.','Invent criteria from a similar task.','Delete the handoff item.']),
('A resource is assigned to two tasks scheduled at the same time. What is the correct tracker action?',['Flag the conflict and preserve both assignments for resolution.','Move one task silently.','Remove one assignment.','Mark both tasks on schedule.']),
('A release checklist has a completed checkbox but no verification record. What should happen?',['Treat completion as unverified until the record is available.','Accept the checkbox as proof.','Delete the checklist row.','Fill in a plausible verification record.']),
('A retrospective identifies an action item but no target date. Which value is appropriate?',['Keep the action item and mark the date pending.','Use the retrospective date as the deadline.','Mark it overdue.','Mark it complete.']),
('A portfolio summary includes projects with different status vocabularies. What should be checked?',['Map them to documented allowed states before aggregating.','Merge all text values by spelling similarity.','Use the first project vocabulary silently.','Drop projects with unfamiliar states.']),
('A task has a source link but its description changed during review. What should the tracker retain?',['Preserve the source link and record the reviewed description consistently.','Remove the link because the text changed.','Keep the old description without review.','Replace the link with an invented one.']),
('A deadline is supplied in a timezone different from the tracker convention. What should happen?',['Convert using the documented convention and preserve the source context.','Treat the clock text as local without checking.','Use the current time.','Delete the timezone information.']),
]
items=[]
for si,(question,opts) in enumerate(scenarios):
 for rep in range(4):
  shift=(si*3+rep)%4
  choices=opts[shift:]+opts[:shift]
  answer='ABCD'[(-shift)%4]
  items.append({'id':f'project_tracker_v18_{si+1:02d}_{rep+1}','target':'artifact-template-project-tracker','question':question,'choices':dict(zip('ABCD',choices)),'answer':answer})
Path('project_tracker_v18_tasks.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf8')
print(len(items))

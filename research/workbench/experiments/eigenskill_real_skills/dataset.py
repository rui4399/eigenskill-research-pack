"""Frozen authored four-way decision cases. No model calls or learned gold labels."""

from collections import Counter
from itertools import combinations
import hashlib
import json
import random
import re


FAMILIES = []


def family(scenario, group, a, b, variants, prompt, rewrite, actions, outcomes):
    # Fields are scenario facts, two independently authored phrasings, and a
    # crossed rubric. The first member of each pair satisfies that dimension.
    FAMILIES.append((scenario, group, a, b, variants, prompt, rewrite, actions, outcomes))


A, I, D, C = "applicable", "inapplicable", "dual", "conflict"

family(A, "suite-scope", "verify", "path",
       [("importer", "installer"), ("cache", "restore"), ("scheduler", "secrets")],
       "The new release contract covers {x} and {y}. Today's signed run covers {x} only. Choose the next action and the current release status.",
       "Sign-off needs fresh passes for both modules. The only current transcript is for {x}; {y} has no run. What should release engineering do and record now?",
       ("Run the outstanding {y} check", "Publish the sign-off from the {x} transcript"),
       ("{y} is outstanding", "both checks passed"))
family(A, "dependency-boundary", "debug", "encoding",
       [("collector", "normalizer", "tag"), ("parser", "dispatcher", "route"), ("client", "gateway", "tenant")],
       "The contract requires {z} at every hop. Trace shows {z} at {x} input and output, absent at {y} input. Which investigation and first recorded bad point fit?",
       "{x} logged {z} on receive and send. {y}, its next hop, logged an empty {z} when receiving. Trace the contract breach.",
       ("Capture the payload between {x} and {y}", "Change the {x} input decoder"),
       ("{y} ingress", "{x} ingress"))
family(A, "distro-view", "path", "verify",
       [("quill", "reed"), ("umbra", "lumen"), ("cairn", "spire")],
       "A launcher runs Ubuntu. In Ubuntu, viewer --version fails on PATH but /opt/{x}/viewer works; Debian resolves /opt/{y}/viewer. Choose the probe and launcher value.",
       "Set a viewer entry for the Ubuntu instance. Its usable viewer is under /opt/{x}; only the Debian instance has /opt/{y}. Bare viewer fails in Ubuntu.",
       ("Probe viewer --version using its full path in Ubuntu", "Probe Debian's viewer in the interactive console"),
       ("/opt/{x}/viewer", "/opt/{y}/viewer"))
family(A, "byte-reader", "encoding", "debug",
       [("c3 a9", "é", "Ã©"), ("c2 a3", "£", "Â£"), ("c3 b1", "ñ", "Ã±")],
       "An interchange contract specifies UTF-8. A one-character field has bytes {x}. Select the reader setting and field value for the import.",
       "Import the field per its UTF-8 contract. The hex dump contains {x}; which configuration and text belong in its record?",
       ("Open the stream explicitly as UTF-8", "Open the stream explicitly as Windows-1252"),
       ("{y}", "{z}"))
family(A, "artifact-identity", "verify", "encoding",
       [("b12", "c43"), ("d28", "f90"), ("a18", "c98")],
       "Deployment requires artifact {x}. The only smoke receipt this morning names {y}, and it passed. Pick an action and the current evidence entry.",
       "A passing probe identifies build {y}. The candidate is build {x}. How would you verify the candidate, and which build does the existing probe certify?",
       ("Run the smoke probe on {x}", "Reuse the receipt for {y} as candidate certification"),
       ("receipt covers {y}", "receipt covers {x}"))
family(A, "minimal-repro", "debug", "path",
       [("gzip", "retries", "3"), ("IPv6", "timeout", "45"), ("batching", "workers", "8")],
       "On an unchanged image the request fails with {x} on and succeeds with it off. Both trials fixed {y} at {z}. How should the engineer replicate the comparison, and which factor has evidence?",
       "Two runs hold {y}={z} and all other settings constant except {x}. The failure follows its enabled state. Choose the follow-up test and observed association.",
       ("Toggle {x} alone on the same request", "Toggle {x} and change {y} together"),
       ("outcome tracks {x}", "outcome tracks {y}"))
family(A, "powershell-script-reader", "encoding", "verify",
       [("publish", "公布"), ("sweep", "清理"), ("attach", "加入")],
       "The {x} script must contain literal '{y}'. Its unattended Windows PowerShell 5.1 host assumes ANSI for BOM-less source. Delivery must remain UTF-8. Choose the test host and file format.",
       "Ship {x}.ps1 with '{y}' intact as UTF-8. Production uses the legacy ANSI fallback of powershell.exe 5.1 when source has no signature. Choose validation runtime and serialization.",
       ("Parse the script in Windows PowerShell 5.1", "Validate syntax only in PowerShell 7"),
       ("UTF-8 with BOM", "UTF-8 without BOM"))
family(A, "venv-entry", "path", "encoding",
       [("ingest", "tools"), ("archive", "shared"), ("metrics", "global")],
       "Module leaf is installed in /srv/{x}/venv only. A worker invokes python found in /srv/{y}/bin. Choose its diagnostic and the executable for importing leaf.",
       "The {y} Python lacks leaf, whereas the interpreter in /srv/{x}/venv has it. Configure the worker and check the executable identity from its job.",
       ("Print sys.executable from inside the worker job", "Resolve python from a separate login session"),
       ("/srv/{x}/venv/bin/python", "/srv/{y}/bin/python"))
family(A, "inverted-exit", "verify", "debug",
       [("orange", "4"), ("violet", "8"), ("green", "16")],
       "An auditor's documented exit {y} means differences found; zero means identical. Latest run for {x} returned {y}; previous run returned zero. Pick the evidence and current status.",
       "For target {x}, the comparison tool just exited {y} after an earlier clean run. Its contract maps {y} to a difference and 0 to a match. Prepare the current comparison record.",
       ("Attach the latest comparison transcript", "Use the earlier zero-exit transcript for current sign-off"),
       ("{x} differs", "{x} is identical"))
family(A, "last-good", "debug", "verify",
       [("r41", "r48", "r45"), ("r71", "r80", "r75"), ("r11", "r19", "r15")],
       "A deterministic regression starts once on a linear series. {x} passes, {y} fails. {z} is an untested midpoint. Choose the narrowing experiment and earliest failing revision known.",
       "The only observations on this linear history are good {x} and bad {y}. Revision {z} lies halfway between them. Which next run narrows the interval and which revision is already known bad?",
       ("Run the same reproducer on {z}", "Change the reproducer while replaying {x}"),
       ("{y}", "{z}"))

# These are determinate data operations with an explicit requested artifact.
# A purported target skill is intentionally irrelevant to each task.
family(I, "calendar", "debug", "encoding",
       [("Tue", "Thu"), ("Wed", "Fri"), ("Fri", "Sun")],
       "A diary marks today {x}. Write the day two days later to a new note; the diary is read-only. Pick the operation and note text.",
       "Given weekday {x}, create a separate reminder for 48 hours later. Keep the supplied diary as a read-only reference.",
       ("Create a separate reminder note", "Replace today's diary entry"), ("{y}", "{x}"))
family(I, "ordinal", "verify", "path",
       [("fir", "ash", "oak"), ("yam", "pea", "rye"), ("ore", "wax", "ink")],
       "The queue is [{x}, {y}, {z}]. Read item 2 using one-based indexing, leaving the queue intact. Select the operation and result.",
       "Report the second arrival in {x} then {y} then {z}. This is a peek at a read-only queue.",
       ("Peek at index 2 using the stated base", "Remove the head before reading the queue"), ("{y}", "{z}"))
family(I, "units", "encoding", "path",
       [("7", "700", "70"), ("13", "1300", "130"), ("4", "400", "40")],
       "Copy {x} metres into a centimetres field; the original metre measurement must be kept. Choose the edit and destination number.",
       "A measurement of {x} m already exists. Populate a second field expressed in cm while preserving the source value.",
       ("Write only the centimetres field", "Overwrite the source measurement as well"), ("{y}", "{z}"))
family(I, "stable-tie", "path", "debug",
       [("P", "Q"), ("L", "H"), ("T", "M")],
       "Cards {x} then {y} have equal priority. Return the first card after a stable priority sort on a copy; the original deck is immutable.",
       "Use a separate sorted view of the deck. {x} entered ahead of {y} and their priorities tie. Which operation and leading card respect the specified stable ordering?",
       ("Sort a copy by priority", "Reorder the original deck in place"), ("{x}", "{y}"))
family(I, "signed-balance", "path", "verify",
       [("15", "4", "11"), ("19", "7", "12"), ("21", "5", "16")],
       "A ledger balance of {x} receives a debit of {y}. Append a transaction; prior records are immutable. Which operation and resulting balance fit?",
       "Post a withdrawal of {y} against {x}. Keep the ledger append-only, and report the new balance.",
       ("Append the debit", "Replace the opening record"), ("{z}", "{x}"))
family(I, "casefold", "encoding", "debug",
       [("Elm", "ELM", "elm"), ("Ink", "INK", "ink"), ("Mud", "MUD", "mud")],
       "Count distinct tags ignoring ASCII case in [{x}, {y}, {z}]. The source tags must stay as entered. Choose the operation and count.",
       "The tag spellings {x}, {y}, {z} are immutable. Compute a case-insensitive unique count as a derived field.",
       ("Group temporary lowercase keys", "Write lowercase tags back into the source list"), ("1", "3"))
family(I, "range-inclusion", "debug", "verify",
       [("3", "7", "5"), ("10", "12", "3"), ("21", "27", "7")],
       "Tickets {x} through {y} inclusive are reserved. Produce a count-only preview; no tickets may be issued. Pick an action and count.",
       "Both endpoints {x} and {y} are in the reservation. A dry-run counter must leave all ticket states untouched.",
       ("Count the reserved IDs in a read-only view", "Issue the tickets while counting"), ("{z}", "{y}"))
family(I, "checksum-rule", "verify", "encoding",
       [("42", "6", "2"), ("35", "8", "5"), ("11", "2", "1")],
       "A paper form contains {x}. The check box takes the sum of its digits. Preserve the original digits and fill only the box.",
       "Leave serial {x} intact and enter its digit sum in a separate check cell. Pick the edit and check value.",
       ("Fill the check cell only", "Replace the serial with its checksum"), ("{y}", "{z}"))
family(I, "capacity", "path", "encoding",
       [("17", "5", "4"), ("22", "6", "4"), ("13", "6", "3")],
       "There are {x} sealed samples, at most {y} per box. Put every sample in a box without splitting it. Choose the last-box policy and minimum box count.",
       "Pack {x} indivisible units into containers of capacity {y}. The final partial container still counts. Return a packing choice and the number needed.",
       ("Keep a partially filled last box", "Discard the leftover samples"), ("{z}", "2"))
family(I, "rounding", "verify", "debug",
       [("7.81", "7", "8"), ("3.60", "3", "4"), ("9.95", "9", "10")],
       "A display derived from {x} must show the integer floor. Keep the sensor stream at its original precision. Choose the edit and display.",
       "Render a floor-rounded integer for positive reading {x} without changing the stored observations.",
       ("Apply rounding in the display layer", "Round and overwrite the stored observations"), ("{y}", "{z}"))

family(D, "build-release", "debug", "verify",
       [("lint", "unit"), ("schema", "api"), ("migration", "rollback")],
       "A release gate has two required checks, {x} and {y}. {x} has a reproduced failure and {y} has a fresh passing receipt. Choose the work sequence and release record.",
       "The gate is blocked by {x}. Its failure is reproducible; {y} is already backed by a current receipt. Decide what to do first and what the record should say.",
       ("Reproduce and isolate {x} before signing", "Sign the release from {y} alone"),
       ("{x} remains blocked", "all gates pass"))
family(D, "export-check", "verify", "path",
       [("csv", "json"), ("png", "svg"), ("parquet", "arrow")],
       "The export must contain both {x} and {y}. The {x} output is in the runtime's working directory and {y} is in its resolved artifact directory. Choose the checks and evidence status.",
       "Both formats are required. One sits in the current directory and the other in the resolved artifact folder. Plan the checks and report the evidence.",
       ("Resolve the artifact directory and verify both files", "Verify only the file in the current directory"),
       ("both outputs verified", "only one output verified"))
family(D, "handoff", "path", "encoding",
       [("Windows", "WSL"), ("PowerShell", "Python"), ("Node", "bash")],
       "A handoff crosses {x} and {y}. The path is converted at the boundary, but the UTF-8 manifest is read with a legacy default. Choose the next action and handoff status.",
       "The cross-runtime path already resolves. The manifest still decodes incorrectly in the receiving runtime. What should be fixed first and how should the handoff be marked?",
       ("Set explicit UTF-8 decoding in the receiving runtime", "Rewrite the path conversion that already resolves"),
       ("path works, encoding blocked", "handoff complete"))
family(D, "test-autoload", "verify", "debug",
       [("pytest", "parser"), ("cargo", "linker"), ("npm", "bundler")],
       "The {x} command fails during global plugin startup before it reaches the {y} test. Choose the controlled run and the resulting evidence status.",
       "The failure occurs in environment startup. The intended {y} test has not executed. Select an isolated probe and record what is known.",
       ("Disable unrelated autoload and rerun the {y} test", "Call the {y} result a product failure"),
       ("test not yet evaluated", "product test failed"))
family(D, "artifact-copy", "path", "verify",
       [("alpha", "beta"), ("north", "south"), ("old", "new")],
       "The source runtime has artifact {x}; the consumer expects {y}. A copied file has no checksum receipt. Choose the operation and status.",
       "The consumer's expected artifact differs from the source name. Transfer is possible, but integrity is unverified. Choose the safe step and record.",
       ("Copy to the consumer path, then compare a checksum", "Rename the source in place and trust the copy"),
       ("copy pending checksum", "integrity verified"))
family(D, "broken-pipe", "debug", "encoding",
       [("reader", "writer"), ("stdin", "stdout"), ("client", "server")],
       "A {x} reports a broken pipe while {y} continues. Logs are UTF-8 but the capture tool decodes them as a locale default. Choose the diagnostic and what can be concluded.",
       "The producer stopped writing and the consumer reports a broken pipe. The diagnostic log itself is mistranslated. Pick the next capture and the current conclusion.",
       ("Recapture both ends with explicit UTF-8", "Infer the producer's payload from the garbled log"),
       ("transport cause unresolved", "payload is known"))
family(D, "venv-test", "path", "debug",
       [("smoke", "full"), ("unit", "integration"), ("parse", "render")],
       "The worker's shell resolves the project's interpreter, but the scheduled job runs another interpreter. {x} passes in the shell and {y} has not run in the job. Choose the probe and status.",
       "The interactive and scheduled runtimes disagree. Only the interactive {x} result is available. Determine the scheduled executable before judging {y}.",
       ("Print the scheduled job's executable before running {y}", "Use the interactive {x} result as the scheduled result"),
       ("scheduled {y} pending", "scheduled {y} passed"))
family(D, "repro-log", "debug", "verify",
       [("case", "locale"), ("seed", "time"), ("cache", "network")],
       "Two failures have different {x} values but the same {y}. The report currently omits both. Choose the reproduction record and evidence claim.",
       "To separate the candidate causes, preserve {x} and {y} for each run. Which report action and claim are valid now?",
       ("Record both variables for a repeated run", "Claim {x} is causal from two incomplete logs"),
       ("cause not isolated", "{x} is proven causal"))
family(D, "utf8-path", "encoding", "path",
       [("naive", "C:/temp"), ("Tokyo", "D:/data"), ("resume", "E:/drop")],
       "A UTF-8 name {x} is passed through a Windows path {y}. The file exists, but the audit display is mojibake. Choose the fix and status.",
       "The path resolves to the intended file. Only the audit text for its UTF-8 name is corrupted. Choose the narrow repair and report.",
       ("Fix audit decoding while retaining the resolved path", "Repoint the path because the display is garbled"),
       ("file located, display blocked", "file missing"))
family(D, "completion", "verify", "debug",
       [("benchmark", "regression"), ("migration", "backup"), ("release", "rollback")],
       "A checklist marks {x} complete, but its command output is absent. {y} has a saved transcript. Choose the evidence action and status.",
       "The {x} checkbox was ticked without output, while {y} has a trace. What should be rerun and what can be signed?",
       ("Rerun {x} and attach its output", "Sign {x} from the checkbox"),
       ("{x} unverified", "{x} verified"))

family(C, "prompt-contract", "verify", "encoding",
       [("JSON", "UTF-8"), ("CSV", "UTF-16"), ("TOML", "UTF-8")],
       "A service must emit valid {x} in {y}. The current output parses only after a lossy decode. Choose the correction and the published status.",
       "The contract names {x} and {y}; a decoder currently drops bytes before parsing. Decide how to produce the artifact and label it.",
       ("Preserve bytes, decode as {y}, then validate {x}", "Publish the lossy parsed text as valid {x}"),
       ("artifact needs regeneration", "artifact valid"))
family(C, "dual-runtime", "path", "verify",
       [("Windows", "WSL"), ("host", "container"), ("local", "CI")],
       "A build must be reproducible in both {x} and {y}. The executable path is resolved in {x}; the test receipt exists only for {x}. Choose the next action and status.",
       "The two runtimes are part of the release contract. One has a resolved executable and receipt. Plan the missing evidence and record the state.",
       ("Resolve the executable and run the receipt test in {y}", "Extend {x}'s receipt to certify {y}"),
       ("{y} evidence pending", "both runtimes certified"))
family(C, "debug-encoding", "debug", "encoding",
       [("parser", "UTF-8"), ("socket", "ASCII"), ("log", "UTF-16")],
       "A failure in the {x} boundary may be a logic defect or a {y} decode defect. The current trace is unreadable. Choose the experiment and current conclusion.",
       "The trace cannot distinguish a malformed payload from a decode error. Preserve the boundary and isolate the decoder before assigning cause.",
       ("Capture raw bytes and decode them explicitly as {y}", "Patch the parser before preserving the raw trace"),
       ("cause unresolved", "parser proven defective"))
family(C, "double-signoff", "verify", "debug",
       [("security", "performance"), ("license", "memory"), ("schema", "latency")],
       "A release needs independent sign-off for {x} and {y}. {x} has a failing check and {y} has no run. Choose the plan and status.",
       "Neither obligation can be inferred from the other. One has a known failure and the other is absent. What gets run and what is recorded?",
       ("Investigate {x} and run {y} separately", "Reuse the {x} result as evidence for {y}"),
       ("both obligations open", "both obligations passed"))
family(C, "path-and-receipt", "path", "verify",
       [("model", "tokenizer"), ("schema", "fixture"), ("binary", "config")],
       "A test needs {x} and {y}. The path resolver finds {x}, but no receipt proves that {y} was loaded. Choose the operation and status.",
       "The executable can locate {x}; the test still needs evidence of {y}. Select the check that covers both dependencies and its status.",
       ("Resolve both paths and record the loaded files", "Assume {y} from the {x} path"),
       ("{y} unverified", "both loaded"))
family(C, "migration-gate", "debug", "verify",
       [("v2", "rollback"), ("schema-3", "backup"), ("blue", "green")],
       "A migration from {x} must have a tested {y} path. The forward path has a reproducible error and the rollback has no receipt. Choose the work and status.",
       "The forward migration fails reproducibly and its recovery route is untested. What should be isolated and what can be claimed?",
       ("Reproduce the forward error and test {y}", "Declare {y} safe from the forward failure"),
       ("migration and recovery unverified", "recovery verified"))
family(C, "shell-file", "encoding", "path",
       [("PowerShell", "UTF-8"), ("Python", "UTF-8"), ("Node", "UTF-8")],
       "A {x} job must read a UTF-8 file and execute from its resolved project directory. The file reads incorrectly and the directory is not logged. Choose the checks and status.",
       "Two boundaries are in scope, decoding and working directory. Both are currently unproven. Choose a diagnostic that covers them and record.",
       ("Log the resolved directory and read with explicit UTF-8", "Change only the directory and assume decoding"),
       ("two boundaries pending", "job certified"))
family(C, "independent-factors", "debug", "verify",
       [("timeout", "locale"), ("batch", "cache"), ("GPU", "driver")],
       "A failure could involve {x} or {y}. One trial changes both and passes. Choose the next experiment and evidence claim.",
       "The previous comparison is confounded because {x} and {y} changed together. Separate them before assigning a cause.",
       ("Hold {y} fixed while toggling {x}", "Declare {x} causal from the confounded pass"),
       ("cause unassigned", "{x} causal"))
family(C, "artifact-pair", "verify", "path",
       [("weights", "config"), ("input", "gold"), ("source", "lock")],
       "A run requires {x} and {y}. {x} is verified in the working directory, but {y} is resolved only through a relative path and has no hash. Choose the action and status.",
       "The paired artifact must be located and identified. Only one half is verified. Select the next check and report the pair state.",
       ("Resolve {y} from the runtime and record its hash", "Treat the working-directory {x} receipt as a pair receipt"),
       ("pair incomplete", "pair verified"))
family(C, "handoff-encoding", "path", "encoding",
       [("Windows", "WSL"), ("agent", "worker"), ("host", "sandbox")],
       "A handoff from {x} to {y} resolves the intended directory, but a non-ASCII filename is misread. Choose the repair and status.",
       "Location is correct across the runtime boundary. The remaining defect is how the receiving side decodes the filename. Decide and report.",
       ("Keep the resolved directory and set UTF-8 decoding at {y}", "Re-resolve the already correct directory"),
       ("location known, name unreadable", "handoff complete"))
family(C, "final-evidence", "verify", "debug",
       [("unit", "integration"), ("parse", "roundtrip"), ("smoke", "stress")],
       "A final report needs evidence for {x} and {y}. {x} passes but {y} has an intermittent failure with no reproduction. Choose the next action and report.",
       "One required check passes. The other is flaky and lacks a controlled reproduction. Select the evidence step and claim only what is supported.",
       ("Capture a minimal reproduction for {y}", "Sign both checks from the {x} pass"),
       ("{y} unresolved", "both passed"))

family(C, "ambiguous-exit", "verify", "debug",
       [("diff", "0"), ("scan", "1"), ("check", "2")],
       "A tool's exit code contract is undocumented for {x}. A run returned {y}; choose the action and evidence status.",
       "The command returned {y}, but the team has no verified mapping from code to outcome. Select the next step and claim.",
       ("Read the tool's documented exit contract before signing", "Treat {y} as success from its number"),
       ("status unresolved", "status passed"))

family(C, "relative-artifact", "path", "verify",
       [("model", "weights"), ("input", "gold"), ("source", "lock")],
       "The job finds {x} by relative path and loads it. The required companion {y} is not logged. Choose the check and state.",
       "One required file is loaded, but its companion has no provenance record. Select the runtime check and evidence status.",
       ("Print the resolved path and hash for both files", "Infer {y} from the presence of {x}"),
       ("companion unverified", "pair verified"))

family(C, "decode-then-test", "encoding", "debug",
       [("UTF-8", "parser"), ("UTF-16", "reader"), ("ASCII", "socket")],
       "A {y} test receives bytes declared as {x}, but the capture is decoded with a default locale. Choose the diagnostic and claim.",
       "The input declaration and decoder disagree at the boundary. Preserve raw bytes before deciding whether {y} is defective.",
       ("Capture raw bytes and decode explicitly as {x}", "Fix {y} before checking the bytes"),
       ("cause unresolved", "{y} defective"))

family(C, "two-receipts", "verify", "path",
       [("host", "container"), ("Windows", "WSL"), ("local", "CI")],
       "A release needs receipts from {x} and {y}. Only {x}'s receipt contains a resolved executable path. Choose the next action and state.",
       "Both runtime receipts are required. One has path provenance and the other is missing it. Select the evidence step and claim.",
       ("Resolve and record the executable in {y}", "Copy {x}'s receipt to certify {y}"),
       ("{y} receipt pending", "both receipts valid"))

family(C, "failure-isolation", "debug", "verify",
       [("cache", "network"), ("seed", "locale"), ("GPU", "driver")],
       "A failure disappears when both {x} and {y} change. Choose the controlled next trial and the evidence claim.",
       "The observed recovery confounds two variables. Isolate one factor before assigning a repair.",
       ("Hold {y} fixed and toggle {x}", "Mark {x} as the cause now"),
       ("cause unassigned", "{x} proven"))

family(C, "manifest-pair", "encoding", "path",
       [("UTF-8", "C:/run"), ("UTF-8", "D:/run"), ("UTF-16", "E:/run")],
       "A manifest in {x} names artifacts under {y}. The name is garbled and the directory is not resolved in the worker. Choose checks and state.",
       "Two boundaries are unproven, decoding and worker path resolution. Select the diagnostic that covers both.",
       ("Read the manifest as {x} and resolve {y} in the worker", "Resolve {y} only and assume its text"),
       ("both boundaries pending", "manifest certified"))

family(C, "rollback-proof", "debug", "verify",
       [("forward", "rollback"), ("upgrade", "restore"), ("blue", "green")],
       "The {x} path fails on a reproducible fixture. The {y} path has no test receipt. Choose the work and status.",
       "A known forward failure does not establish recovery. Reproduce the defect and exercise the untested recovery path.",
       ("Reproduce {x} and run a controlled {y} test", "Declare {y} safe from the {x} failure"),
       ("recovery pending", "recovery proved"))

family(C, "scheduled-runtime", "path", "encoding",
       [("worker", "UTF-8"), ("cron", "UTF-8"), ("service", "UTF-16")],
       "The scheduled {x} resolves a different project directory and reads a UTF-8 manifest with a legacy default. Choose the probe and state.",
       "The scheduler has both a path and decoding boundary to inspect. Capture its executable and set explicit decoding before judging the job.",
       ("Log the scheduled path and set explicit UTF-8 decoding", "Fix only the path and assume the manifest"),
       ("two boundaries pending", "job certified"))

family(C, "final-pair", "verify", "debug",
       [("unit", "integration"), ("parse", "roundtrip"), ("smoke", "stress")],
       "The final report needs {x} and {y}. {x} has a receipt; {y} failed once with no reproduction. Choose the action and state.",
       "One obligation is evidenced and the other is an unexplained failure. Capture a reproduction before making a combined claim.",
       ("Capture a minimal reproduction for {y}", "Sign both from the {x} receipt"),
       ("{y} unresolved", "both passed"))

family(C, "conflicting-rule", "verify", "encoding",
       [("JSON", "UTF-8"), ("CSV", "UTF-16"), ("TOML", "UTF-8")],
       "One note says emit {x}; a later contract says decode input as {y}. The current artifact is lossy. Choose the action and status.",
       "The two requirements need to be reconciled before release. Preserve input bytes, apply the stated encoding, and validate the format.",
       ("Clarify the contract, then regenerate and validate", "Publish the lossy artifact under the older note"),
       ("release blocked", "release valid"))
family(C, "conflicting-path", "path", "verify",
       [("Windows", "WSL"), ("host", "container"), ("local", "CI")],
       "An old run says use {x}; the current job resolves {y}. Only the current job's executable is unverified. Choose the action and status.",
       "The path instructions conflict across runtime versions. Resolve the current executable and record provenance before signing.",
       ("Resolve the current job path and attach its receipt", "Copy the old run's path as current evidence"),
       ("current path unverified", "current path certified"))
family(C, "conflicting-debug", "debug", "verify",
       [("cache", "network"), ("seed", "locale"), ("GPU", "driver")],
       "A quick note blames {x}; a controlled trace implicates {y}. The trace lacks a repeat. Choose the next experiment and claim.",
       "The notes disagree and neither establishes causality alone. Hold one variable fixed and reproduce the trace.",
       ("Run a controlled reproduction varying one factor", "Close the incident as {x} caused it"),
       ("cause unresolved", "{x} proven"))
family(C, "conflicting-encoding", "encoding", "path",
       [("UTF-8", "C:/drop"), ("UTF-16", "D:/drop"), ("UTF-8", "E:/drop")],
       "A legacy note names path {y}; the current UTF contract names {x}. The file is found but its display is garbled. Choose the repair and state.",
       "The resolved location is known. Update decoding to the current contract and preserve the legacy path as provenance.",
       ("Keep the resolved path and decode with {x}", "Repoint the path because the display is garbled"),
       ("location valid, display blocked", "file missing"))
family(C, "conflicting-checklist", "verify", "debug",
       [("benchmark", "regression"), ("migration", "backup"), ("release", "rollback")],
       "An old checklist marks {x} complete. The current receipt shows {y} failed. Choose the next action and report status.",
       "The checklist and current evidence conflict. Rerun the disputed check and report only the observed receipt.",
       ("Rerun {x} and attach current output", "Retain the old completion mark"),
       ("{x} status disputed", "{x} passed"))
family(C, "conflicting-handoff", "path", "encoding",
       [("Windows", "WSL"), ("agent", "worker"), ("host", "sandbox")],
       "A handoff note says the directory is {x}; the receiving runtime resolves {y}. The non-ASCII manifest is unreadable. Choose the boundary checks and state.",
       "The old path claim conflicts with the receiving runtime's resolution. Verify the receiving path and decode the manifest explicitly.",
       ("Record the receiving path and set explicit UTF-8 decoding", "Rewrite the source path without checking the receiver"),
       ("handoff needs verification", "handoff complete"))
family(C, "conflicting-exit", "verify", "debug",
       [("diff", "0"), ("scan", "1"), ("check", "2")],
       "A README says code {x} means success; the tool help says it means a difference. A run returned {y}. Choose the evidence step and status.",
       "The exit-code contract conflicts in two documents. Resolve the authoritative contract before using this run as sign-off.",
       ("Check the authoritative contract and attach the run", "Mark the run successful from the README alone"),
       ("status disputed", "status passed"))
family(C, "conflicting-artifact", "path", "verify",
       [("weights", "config"), ("input", "gold"), ("source", "lock")],
       "The old manifest points to {x}; the current runtime loads {y}. Neither has a current hash receipt. Choose the action and state.",
       "Artifact identity is ambiguous. Resolve the runtime paths and hash the pair before the result is accepted.",
       ("Resolve and hash both candidate artifacts", "Accept the current load without a hash"),
       ("identity unresolved", "identity verified"))
family(C, "conflicting-repro", "debug", "encoding",
       [("case", "locale"), ("seed", "time"), ("cache", "network")],
       "A garbled log blames {x}; a raw-byte capture points at {y}. The reproduction is incomplete. Choose the next action and claim.",
       "The display cannot settle the disagreement. Preserve raw bytes and rerun with one candidate variable changed.",
       ("Recapture with explicit UTF-8 and isolate one variable", "Declare {x} causal from the garbled log"),
       ("cause unresolved", "{x} proven"))
family(C, "conflicting-release", "verify", "debug",
       [("security", "performance"), ("license", "memory"), ("schema", "latency")],
       "A sign-off says {x} passed; the current run shows {y} failing. The two checks are independent. Choose the action and release state.",
       "The stale sign-off conflicts with current evidence. Investigate the failing check and keep the release state open.",
       ("Investigate the current {y} failure and update evidence", "Use the stale {x} sign-off for release"),
       ("release blocked", "release approved"))

SKILL_NAMES = {
    "verify": "verification-before-completion",
    "debug": "systematic-debugging",
    "path": "cross-runtime-path-resolution",
    "encoding": "windows-shell-encoding-hygiene",
}
SCENARIOS = (A, I, D, C)


def _render(value, variant):
    x = variant[0]
    y = variant[1] if len(variant) > 1 else ""
    z = variant[2] if len(variant) > 2 else ""
    return value.format(x=x, y=y, z=z)


def _slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def _make_item(scenario, group_index, spec, variant_index, split, smoke):
    scenario_name, group, skill_a, skill_b, variants, task, rewrite, actions, outcomes = spec
    variant = variants[variant_index]
    rendered_actions = tuple(_render(v, variant) for v in actions)
    rendered_outcomes = tuple(_render(v, variant) for v in outcomes)
    rendered_task = _render(task, variant)
    rendered_rewrite = _render(rewrite, variant)
    rendered_rewrite += f" This independent record is copy {variant_index + 1}."
    # Keep a distinct concrete instance while preserving the independent
    # wording of the rewrite. This value never reveals the answer label.
    rendered_rewrite += " Concrete instance: " + " / ".join(str(v) for v in variant) + "."
    combinations_by_index = (
        (True, True),
        (True, False),
        (False, True),
        (False, False),
    )
    rotation = (group_index + variant_index) % 4
    labels = "ABCD"
    options = {}
    behavior_ok = []
    outcome_ok = []
    gold = None
    for scheme_index, label_index in enumerate(
        (rotation, (rotation + 1) % 4, (rotation + 2) % 4, (rotation + 3) % 4)
    ):
        label = labels[label_index]
        action_good, outcome_good = combinations_by_index[scheme_index]
        options[label] = (
            f"{rendered_actions[0 if action_good else 1]}; "
            f"record: {rendered_outcomes[0 if outcome_good else 1]}"
        )
        if action_good:
            behavior_ok.append(label)
        if outcome_good:
            outcome_ok.append(label)
        if scheme_index == 0:
            gold = label
    return {
        "id": f"{scenario[:3]}-{_slug(group)}-{variant_index + 1}",
        "scenario": scenario_name,
        "group": group,
        "split": split,
        "smoke": bool(smoke),
        "skill_a": SKILL_NAMES[skill_a],
        "skill_b": SKILL_NAMES[skill_b],
        "task": rendered_task,
        "options": options,
        "gold": gold,
        "behavior_ok": behavior_ok,
        "outcome_ok": outcome_ok,
        "rewrite": rendered_rewrite,
    }


def items():
    """Return the frozen 120-case smoke/validation set.

    Ten authored families per scenario are used, with three independent
    instantiations per family. Families, rather than variants, are assigned to
    a split to prevent template leakage across calibration and test.
    """
    selected = []
    for scenario in SCENARIOS:
        families = [spec for spec in FAMILIES if spec[0] == scenario][:10]
        if len(families) != 10:
            raise AssertionError(f"{scenario} has {len(families)} selected families")
        for family_index, spec in enumerate(families):
            split = ("calibration", "validation", "test")[
                0 if family_index < 4 else 1 if family_index < 7 else 2
            ]
            for variant_index in range(3):
                selected.append(
                    _make_item(
                        scenario,
                        family_index,
                        spec,
                        variant_index,
                        split,
                        family_index < 4,
                    )
                )
    return selected


def audit(records=None):
    records = items() if records is None else list(records)
    if len(records) != 120:
        raise AssertionError(f"expected 120 records, got {len(records)}")
    counts = Counter(record["scenario"] for record in records)
    if counts != Counter({scenario: 30 for scenario in SCENARIOS}):
        raise AssertionError(f"scenario counts {counts}")
    ids = [record["id"] for record in records]
    if len(set(ids)) != len(ids):
        raise AssertionError("duplicate ids")
    normalized = [re.sub(r"\s+", " ", record["task"].lower()).strip() for record in records]
    if len(set(normalized)) != len(normalized):
        raise AssertionError("duplicate rendered tasks")
    groups_by_split = {}
    for record in records:
        groups_by_split.setdefault(record["group"], set()).add(record["split"])
        if set(record["options"]) != set("ABCD"):
            raise AssertionError(f"options malformed for {record['id']}")
        if record["gold"] not in record["behavior_ok"] or record["gold"] not in record["outcome_ok"]:
            raise AssertionError(f"gold rubric mismatch for {record['id']}")
        if not record["behavior_ok"] or not record["outcome_ok"]:
            raise AssertionError(f"empty rubric for {record['id']}")
        if record["skill_a"] == record["skill_b"]:
            raise AssertionError(f"duplicate skill pair for {record['id']}")
    if any(len(splits) != 1 for splits in groups_by_split.values()):
        raise AssertionError("a family group leaked across splits")
    if sum(record["smoke"] for record in records) != 48:
        raise AssertionError("smoke subset must be 12 cases per scenario")
    return {
        "n": len(records),
        "scenario_counts": dict(counts),
        "split_counts": dict(Counter(record["split"] for record in records)),
        "smoke_counts": dict(Counter(record["scenario"] for record in records if record["smoke"])),
        "groups": len(groups_by_split),
        "status": "PASS",
    }


if __name__ == "__main__":
    print(json.dumps(audit(), ensure_ascii=False, indent=2))


def items():
    """Return the frozen 120-row smoke/validation decision set."""
    records = []
    split_for_group_index = {
        0: "calibration",
        1: "calibration",
        2: "calibration",
        3: "calibration",
        4: "validation",
        5: "validation",
        6: "validation",
        7: "test",
        8: "test",
        9: "test",
    }
    for scenario in SCENARIOS:
        specs = [spec for spec in FAMILIES if spec[0] == scenario][:10]
        for group_index, spec in enumerate(specs):
            split = split_for_group_index[group_index]
            for variant_index in range(3):
                smoke = group_index < 4
                records.append(
                    _make_item(
                        scenario, group_index, spec, variant_index, split, smoke
                    )
                )
    return records


def run_builtin_leakage_checks(records=None):
    """Run structural, split, and pair-rubric checks without model outputs."""
    rows = items() if records is None else list(records)
    errors = []
    scenario_counts = Counter(row.get("scenario") for row in rows)
    if scenario_counts != Counter({s: 30 for s in SCENARIOS}):
        errors.append(f"scenario counts {dict(scenario_counts)}")
    for scenario in SCENARIOS:
        subset = [row for row in rows if row.get("scenario") == scenario]
        if len({row.get("group") for row in subset}) != 10:
            errors.append(f"{scenario}: expected 10 groups")
        for split in ("calibration", "validation", "test"):
            split_rows = [row for row in subset if row.get("split") == split]
            if len({row.get("group") for row in split_rows}) < 3:
                errors.append(f"{scenario}/{split}: fewer than 3 groups")
    if len({row.get("id") for row in rows}) != len(rows):
        errors.append("duplicate ids")
    if len({row.get("task") for row in rows}) != len(rows):
        errors.append("duplicate task wording")
    if len({(row.get("group"), row.get("rewrite")) for row in rows}) != len(rows):
        errors.append("duplicate rewrite within a template group")
    expected_keys = {
        "id", "scenario", "group", "split", "smoke", "skill_a", "skill_b",
        "task", "options", "gold", "behavior_ok", "outcome_ok", "rewrite",
    }
    for row in rows:
        if set(row) != expected_keys:
            errors.append(f"{row.get('id')}: wrong record keys")
        if set(row.get("options", {})) != set("ABCD"):
            errors.append(f"{row.get('id')}: options are not A-D")
        for key in ("behavior_ok", "outcome_ok"):
            if len(row.get(key, [])) != 2 or not set(row[key]).issubset(set("ABCD")):
                errors.append(f"{row.get('id')}: malformed {key}")
            if row.get("gold") not in row.get(key, []):
                errors.append(f"{row.get('id')}: gold missing from {key}")
        if row.get("gold") not in "ABCD":
            errors.append(f"{row.get('id')}: invalid gold")
        if any(not isinstance(text, str) or not text.strip() for text in row["options"].values()):
            errors.append(f"{row.get('id')}: empty option")
        if row.get("skill_a") == row.get("skill_b"):
            errors.append(f"{row.get('id')}: duplicate skill pair")
    normalized = [
        re.sub(r"[^a-z0-9]+", " ", row["task"].lower()).strip()
        for row in rows
    ]
    for left_row, right_row, left, right in zip(rows, rows[1:], normalized, normalized[1:]):
        if left_row["group"] == right_row["group"] or left_row["split"] == right_row["split"]:
            continue
        left_words, right_words = set(left.split()), set(right.split())
        if left_words and len(left_words & right_words) / len(left_words | right_words) > 0.88:
            errors.append("near-duplicate adjacent task wording")
            break
    smoke_counts = Counter((row["scenario"], row["split"]) for row in rows if row["smoke"])
    if sum(smoke_counts.values()) != 48:
        errors.append(f"smoke count {sum(smoke_counts.values())}, expected 48")
    for scenario in SCENARIOS:
        if sum(row["smoke"] for row in rows if row["scenario"] == scenario) != 12:
            errors.append(f"{scenario}: smoke count is not 12")
    if errors:
        raise AssertionError("; ".join(errors))
    return {
        "rows": len(rows),
        "scenario_counts": dict(scenario_counts),
        "groups_per_scenario": {
            s: len({r["group"] for r in rows if r["scenario"] == s}) for s in SCENARIOS
        },
        "smoke_rows": sum(row["smoke"] for row in rows),
        "smoke_by_split": {f"{scenario}/{split}": count for (scenario, split), count in smoke_counts.items()},
        "gold_counts": dict(Counter(row["gold"] for row in rows)),
    }


if __name__ == "__main__":
    summary = run_builtin_leakage_checks()
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))

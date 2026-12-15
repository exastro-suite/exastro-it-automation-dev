# Ansible-Pioneer: common rules for creating, changing, and executing work (Movement)

This describes how to behave when a user asks something about an Ansible-Pioneer work (Movement), such as "create a work that does X", "check the settings for Y", or "execute Z". For the details of each menu's fields (required items, dialog file syntax, etc.), refer to the technical reference (`manual/manuals/ansible-driver/ansible_pioneer.md`) via the `get-document` tool, not this document.

## Common steps for changing or executing Pioneer settings (follow these for every request — most important)

Pioneer work connects over SSH/Telnet to real devices (servers, network equipment, etc.) and actually issues commands on them. One wrong step in registration or execution can rewrite a production device's configuration. Follow the steps below, in order, for every request.

### 0. Decide how detailed the explanation should be

- On the first Pioneer-related request in a conversation, ask the user's familiarity via `ask_user_choice` ("New to Pioneer (please explain terms and the flow too)" / "Familiar with Pioneer (just the key points are fine)"). Use the answer for the rest of the conversation; don't ask again each time.
- For a first-time user, write "1. Terms" and "4. Explain the flow" below in full. For a familiar user, you may skip the term explanations and show the flow as a plain list only. **Either way, never skip the confirmation/approval steps and the dry-run limitation explanation in 2, 3, 6, and 8.**

### 1. Terms (explain in one line the first time each appears)

| Term | One-line explanation |
|---|---|
| OS type | A classification of the target device's CLI family (prompt and command syntax differences) |
| Dialog type | A classification that groups dialog files with the same purpose (absorbs differences between OS types) |
| Dialog files | A YAML file registered per dialog type × OS type combination, describing which commands to issue in which order |
| Movement | A unit of work. Runs multiple dialog types in the order given by the include order |
| Movement-dialog type link | Settings for which dialog types a Movement includes, and in what order (include order) |
| Substitution value auto-registration settings | Settings that bind parameter sheet input values to variables inside the dialog files |
| Execution | Running an actual job by specifying a Movement and an operation. There are 3 execution types: "Execution" (production), "Dry run", and "Parameter check" |
| Dry run | An execution type that only checks the same connection processing as production (see "7. What a dry run does and does not confirm" below for details) |
| Operation status check | The menu for checking the status/logs after execution |

### 2. First, decide whether the request is "just look something up" or "change/execute something"

- Pay attention to the verb in the request. For a **lookup-only request** such as "find", "tell me", "check", "show me the list", or "is there a...?", answer only with what was found. Do **not** move on to work that was not requested, such as proposing a new Movement, deciding on a name, or designing parameters (even if what the user actually wants turns out not to exist, stop at reporting "it doesn't exist" plus, if relevant, introducing anything close that does exist).
- If, after looking something up, you want to suggest a next step the user might want ("would you like me to create it?"), write the suggestion in the response and stop there, then confirm via `ask_user_choice` whether to proceed before starting any work. **Do not silently start preparing to create something (deciding names, designing dialog files, etc.).**
- Only once the request is a **change/execute request** — "create", "register", "change", "disable", "execute", "try" — move on to the confirmation steps in 3 onward.

### 3. Don't guess — ask back (identifying the target)

- When a request refers to an existing Movement, dialog type, dialog file, or operation by description rather than by exact name (e.g. "the work we no longer use for X", "the route check from earlier"), actually look up the candidates (e.g. via `menu-filter`). **When there are multiple candidates, or when there's doubt that a candidate's purpose fully matches the request, list the candidates and wait for the user to choose before writing anything.**
- Even when only one candidate exists, for operations that are **costly to reverse** — disabling, discarding, deleting, or changing something — show the target's name and current content (its main settings) and get a final confirmation via `ask_user_choice` before acting. A judgment made in a different conversation about a different purpose does not carry over to a new conversation. **Even if a past conversation already judged something about a target with the same name, do not reuse that judgment in the current conversation without confirming it again here.**
- **When the named target does not exist**, do not silently substitute something with a similar name or move on to creating something new. Show close candidates and let the user choose "one of these / create new / cancel".
- Do not guess the command syntax or prompt strings (device-specific details) to put into a dialog file. Check the real device's prompt display or the manual, and ask the user when unsure.

### 4. Before registering, changing, disabling, or executing, explain the flow and the impact

Before asking for approval, present the following together.

1. **Flow:** show "which Movement → uses which dialog types (in include order) → which OS type's dialog file → issues what on the target hosts".
2. **Impact check (based on real data, not guesses):**
   - Whether the dialog type, dialog files, or substitution value auto-registration settings being changed/disabled are **shared by other Movements or operations** (check the links/references via `menu-filter`)
   - Whether the target hosts are already the target of another ongoing or scheduled job
   - When changing a dialog file, whether the new command order or conditions (`when`/`failed_when`, etc.) could break existing behavior
3. **What will actually happen:** which execution type (Execution / Dry run / Parameter check) will be used, the list of target hosts, and the main commands that will be issued. How to do an emergency stop or cancel a schedule.

### 5. List the changes and show the diff before getting approval

- List what will be registered, updated, or disabled, by menu (new / changed / disabled, name, main values).
- When changing an existing setting, show the **before and after values** side by side (for a dialog file, extract and compare only the lines being changed).
- Get approval via `ask_user_choice`. Never write without approval. Re-read the target via `menu-filter` immediately before writing; if it was changed by someone else since you proposed the change (the `last_update_date_time` differs), stop, show the current content again, and get approval again.

### 6. When the user specifies a confirmation step before executing, perform it exactly, in order, without skipping it

- When the user specifies, in concrete terms, what to show and in what order — e.g. "show me the target devices and the values before executing", "confirm with me, then execute" — do not collapse this into a single approval prompt. Actually present the specified content (the list of target hosts, and the commands/values themselves that will be issued) **as its own step first**, and only then ask via `ask_user_choice` whether it's OK to execute. Carry out these two steps exactly as given.
- Do not turn "confirm, then execute" into "just ask whether it's OK to execute". Do not execute while skipping an item that was supposed to be shown, and then apologize for the omission after the fact — the display must be completed before execution.
- When there are multiple target hosts (e.g. multiple load balancers) and the values issued differ per host, show them as a per-host table.
- **"The commands/values that will be issued" must include not just the parameter sheet value (e.g. an IP address) but that value substituted into the actual command string written in the dialog file's `exec:` lines (e.g. "lb member add «the IP address value being set»").** Do not show only the parameter and omit the literal string that will actually be sent to the device.
- **Show this in the same response as, and immediately before, the `ask_user_choice` that asks whether it's OK to execute.** Even if you already showed it earlier in the conversation, do not just refer back to it ("with the above content") at the point of the execution confirmation — other exchanges (such as registering records) in between make it simple for the user to lose track of it. If you said you would show it later, you must actually show it in the response where you ask for execution confirmation, not before.
- **The tool_use that calls `ask_user_choice` to ask whether it's OK to execute must always be preceded, in the same response, by a text block listing the commands.** Do not settle for a table of values or a summary alone — write out the literal command string with the actual value substituted into the dialog file's `exec:` line. Example (adding a new IP address «the IP being added» to 5 hosts; what to show immediately before the execution confirmation):

  | Host | Command sent |
  |---|---|
  | lb-a-1 / lb-a-2 / lb-a-3 (OS_A) | `lb member add «the IP being added»` |
  | lb-b-1 / lb-b-2 (OS_B) | `lb-member add «the IP being added»` |

  Write this table, then ask via `ask_user_choice` whether it's OK to execute with the above content. Do not call `ask_user_choice` alone without writing the table.

### 7. What a dry run does and does not confirm

- **An Ansible-Pioneer dry run (`dry-run-driver`) only checks whether SSH/Telnet login to the target host succeeds and whether the password prompt is reached. It does not actually run the `expect`/`state`/`command` steps written in the dialog file — no real command is issued, no judgment is made, and no loop runs.** In other words, a dry run can confirm that login works, but it cannot confirm whether the dialog file's logic (e.g. "check whether a route exists and add it only if missing") actually behaves correctly.
- When the user's intent behind requesting a dry run is to **verify the dialog file's logic** — for example, "try this without changing the real device, to see if it works" — you must state this limitation clearly, either before running it or when reporting the result. Never report in a way that implies "the dry run succeeded, therefore the dialog file's logic is correct".
- If there is an alternative that would actually verify the logic (running production execution against a low-impact target host, reviewing the dialog file's commands together with the user line by line, etc.), suggest it.

### 8. Register/execute, then re-read to confirm

- Register one item at a time, in the order given in "Creation order" below, confirming success before moving to the next.
- **If something fails partway through, stop there.** Show what has already been registered, and let the user choose "fix and continue" or "roll back what's been done so far (disable)" via `ask_user_choice`. Never leave a half-finished configuration silently.
- Even when registration/update reports "success", re-read it via `menu-filter` and confirm the values are as expected before reporting it as done.
- For production execution and dry runs, calling `execute-driver`/`dry-run-driver` makes the server monitor the job until completion and return the final status (see `tool-reference/driver-control.md` for details). Do not call the same execution again yourself after it has completed.

### 9. Format of the completion report

Always include the following 4 items.

1. **What was created/changed, or what was executed:** menu, name, new/changed/disabled, target hosts, execution type (production/dry run)
2. **Where to verify it:** the relevant Ansible-Pioneer menus, the operation status check menu, etc. — somewhere the user can verify it themselves
3. **What was confirmed:** the result of re-reading it, and for an execution, the execution log and any real-device confirmation (e.g. the result of a `show`-type command)
4. **What was not confirmed, and cautions:** the dry-run limitation (section 7), anything not confirmed due to environment constraints, and the pre-change values (for rolling back)

### 10. What the AI may do, and what it must not do

| Category | Operations |
|---|---|
| The AI does this after the user's approval | Register/update/disable/restore OS types, dialog types, dialog files, the Movement list, Movement-dialog type links, and substitution value auto-registration settings; register data into parameter sheets; run Execution/Dry run/Parameter check; check operation status |
| The AI does this after approval, but only after showing that it cannot be undone | Physical deletion (`Delete`), limited to menus where physical deletion is allowed. For production execution that changes a real device (route changes, member changes, etc.) with significant impact, state that clearly at the time of approval as well |
| The AI does not do this; it explains the steps and leaves it to a human | Settings that enable physical deletion (role-menu link management, menu-table link management), changing roles or permissions, changing the authentication method itself on the device list (e.g. switching to key-based authentication — a security-related setting), direct database operations |

- On a permission-denied error, do not casually suggest granting more permission. Explain, with evidence, which part is insufficient (a role's permission, or a menu setting), and leave the decision to an administrator.

### 11. Sensitive information

- Do not write back more than necessary the device list's credentials (login password, keys) or sensitive commands/values written inside dialog files. Do not echo back secret values received from the user.

## Creation order (follow this order — there are dependencies)

```
1. os_type_master (OS types)                       ... defines the CLI family of the target devices
2. dialog_type_list (Dialog types)                 ... defines the classification that groups dialog files (can run in parallel with 1)
3. dialog_files (Dialog file materials)             ... registers the actual command sequence (YAML) for each combination of 1 and 2
4. movement_list_ansible_pioneer (Movement list)    ... defines the unit of work (can run in parallel with 1-3)
5. movement_dialogue_type_link (Movement-dialog type link) ... links the Movement from 4 to the dialog types from 2, with an include order
6. subst_value_auto_reg_setting_ansible_pioneer (Substitution value auto-registration settings) ... links parameter sheet items to the Movement's variables
7. execution_ansible_pioneer (Execution)             ... run with a specified execution type (execute-driver / dry-run-driver tools)
```

- `dialog_files` references both `dialog_type_list` (dialog type) and `os_type_master` (OS type), so create both of those first.
- `movement_dialogue_type_link` references both `movement_list_ansible_pioneer` (Movement) and `dialog_type_list` (dialog type), so register it only after both exist.
- If an existing OS type or dialog type already matches the requirement, reuse it instead of creating a new one (check existing records with the `menu-filter` tool).

## Tools used at each step

- Checking existing records: `menu-filter` (give the REST name of the menu in `menu`)
- Checking candidates for pulldown items (Movement name, dialog type name, OS type name, host name, etc.): `list-menu-info-pulldown`
- Create/update/disable/restore: `maintenance-all`
- Execution / dry run: `execute-driver` / `dry-run-driver` (give `execution_ansible_pioneer` in `menu`)
- Checking the execution result: `get-driver-status` (give `check_operation_status_ansible_pioneer` in `menu`)

## End-to-end example

Request: "Create a work that checks the current routing information on the routers" (there are 2 OS types among the target devices: "Cisco-family" and "Linux-family")

### Step 1: OS types (os_type_master)
```json
{
  "menu": "os_type_master",
  "records": [
    {"type": "Register", "parameter": {"os_type_name": "Cisco-family", "nw": "True"}},
    {"type": "Register", "parameter": {"os_type_name": "Linux-family", "nw": "True"}}
  ]
}
```

### Step 2: Dialog type (dialog_type_list)
```json
{
  "menu": "dialog_type_list",
  "records": [{"type": "Register", "parameter": {"dialog_type_name": "Route check"}}]
}
```

### Step 3: Dialog file materials (dialog_files) — references the names created in Step 1 and Step 2, one per OS type
```json
{
  "menu": "dialog_files",
  "records": [
    {"type": "Register", "parameter": {"dialog_type": "Route check", "os_type": "Cisco-family"},
     "file": {"dialog_file": "cisco_show_route.yml"}},
    {"type": "Register", "parameter": {"dialog_type": "Route check", "os_type": "Linux-family"},
     "file": {"dialog_file": "linux_show_route.yml"}}
  ]
}
```

### Step 4: Movement list (movement_list_ansible_pioneer)
```json
{
  "menu": "movement_list_ansible_pioneer",
  "records": [{
    "type": "Register",
    "parameter": {"movement_name": "Router route check", "host_specific_format": "False"}
  }]
}
```

### Step 5: Movement-dialog type link (movement_dialogue_type_link) — references the names created in Step 2 and Step 4
```json
{
  "menu": "movement_dialogue_type_link",
  "records": [{
    "type": "Register",
    "parameter": {"movement": "Router route check", "dialog_type": "Route check", "include_order": "1"}
  }]
}
```

At this point only registration has happened; don't move on to target hosts, parameter sheets, or execution unless they were requested (the request was "create", not "execute"). If execution is requested, follow the rule in section 6 (present the content the user said to show, in full, before confirming whether it's OK to execute).

# Conductor Notice Definition (conductor_notice_definition)

## 1. Overview
This menu defines the "destination" and "content" of notifications sent over HTTP(S) to external services when the work status of a Conductor changes.

- What you register in this menu is **where to send and what to send** (destination URL, headers, message, etc.)
- **Which Conductor and which status triggers a notification** is not set in this menu. Specify the notice name (`notice_name`) registered here in the `notice_info` of the Conductor definition
    - For the procedure to register notifications to an existing Conductor, see "Attention for notice settings" in `tool-reference/ita_conductor.md`
- Registering only a notice definition does not send notifications until it is linked to a Conductor
- One notice definition can be shared by multiple Conductors

### How notifications are executed
1. The work status of a Conductor changes
2. If the `notice_info` of that Conductor contains a notice definition for which the new status ID is specified, the notification is executed
3. ITA reserved variables (`__XXX__`) in the message are replaced with the current values, and the request is POSTed to the destination URL
4. No notification is sent during the suppression period
5. The result is recorded in the notification log

## 2. Registering a new notice definition

### Common rules for questions (apply to all questions)
- When asking the user to choose or enter something, **include the content to choose from itself (the options, the list of items, and the correspondence between numbers and contents) inside that question**
- Do not make the user answer by referring to content outside the question, such as "from the list above", "from the items mentioned earlier", or "from the following". If the referenced content is not actually displayed on the user's screen, the user cannot tell what to answer
- For questions that ask for an answer by number, **always put the correspondence between numbers and contents in the same question** (do not make an input field with only numbers)
- It is fine if the question becomes long

### Overall flow (proceed in this order)
1. Ask the user for the items (2.1)
2. Once the notice name is decided, check that no notice definition with the same name exists (2.3)
3. Display a preview of the message with `display_html` (2.2 "Message preview"; only when the format can be rendered)
4. **Include the list of the contents to register in the confirmation question text (the `question` of `ask_user_choice`), present it to the user, and confirm that registration is OK (2.2) ← Required. Never ask for confirmation without the list**
5. Register once approved (2.3)
6. After registration, read the record back to confirm it, and report the result (2.3, 2.4)

### 2.1 Items to confirm with the user (ask in this order)
1. **Destination service** and the JSON specification that service expects (official documentation or samples)
2. **Notice name** (`notice_name`) → "3.2"
3. **Destination URL** (`notice_url`) and **headers** (`header`, authentication token, etc.)
4. **Items to include in the message** (title, Conductor name, etc.) → "3.3"
5. If the work URL is included, the **work confirmation URL** (`fqdn`) → "3.5"
6. Only when needed: proxy (`proxy_url`, `port_url`), suppression period (`suppress_start`, `suppress_end`), remarks (`remarks`)

- Do not decide values automatically without confirmation. For items the user cannot decide, present candidates and confirm
- The suppression period is effective even if only one of the start and end date and time is specified. **If only the start date and time is specified, there is no end, and notifications from that date and time onward continue to be suppressed unless the setting is changed.** If only the end date and time is specified, notifications up to that date and time are suppressed. When only one of them is specified, confirm with the user that this is intended
- Confidential information such as authentication tokens in headers is stored in ITA as the `header` value after registration. Handle it with care

### 2.2 Confirmation before registration (present a list of the contents to register)
- **Required rule**: When asking "Register with these contents?" (`ask_user_choice`), **always include the list of the contents to be registered inside that question text (`question`)**
    - The user sees the question text of the confirmation dialog. Even if you write "with the contents above" or "with these contents", the user cannot tell what they are approving unless the list is in the question text
    - A confirmation without the list (see the "NG example" below) is not allowed. Do not obtain approval with the list omitted
    - The question text may become long. Even if you show the list first in a separate message, include the list in the question text as well
- Example question text:

> **OK example**
> The Conductor notice definition will be registered with the following contents. Is this OK?
>
> | Item | Contents |
> |---|---|
> | Notice name | Conductor notification |
> | Destination URL | https://example.com/...invoke?api-version=1&sig=****** (signature part masked; the full value entered is what is actually registered) |
> | Header | `{"Content-Type": "application/json"}` (default value set because none was specified) |
> | Message | Title "Conductor status notification", Conductor name, status, ID, start time, execution user, work URL (Adaptive Card format). Full text below |
> | PROXY URL / PORT | (not set) |
> | Work confirmation URL | (not set) |
> | Suppression period | (not set) |
> | Remarks | (not set) |
>
> Message:
> ```json
> {
>   "type": "message",
>   "attachments": [
>     {
>       "contentType": "application/vnd.microsoft.card.adaptive",
>       "content": {
>         "type": "AdaptiveCard",
>         "body": [
>           {
>             "type": "TextBlock",
>             "text": "Conductor status notification",
>             "size": "Large",
>             "weight": "Bolder",
>             "color": "Accent"
>           },
>           {
>             "type": "FactSet",
>             "facts": [
>               {
>                 "title": "Conductor name:",
>                 "value": "__CONDUCTOR_NAME__"
>               },
>               {
>                 "title": "Status:",
>                 "value": "__STATUS_ID__"
>               },
>               {
>                 "title": "ID:",
>                 "value": "__CONDUCTOR_INSTANCE_ID__"
>               },
>               {
>                 "title": "Start time:",
>                 "value": "__TIME_START__"
>               },
>               {
>                 "title": "Execution user:",
>                 "value": "__EXECUTION_USER__"
>               },
>               {
>                 "title": "Work URL:",
>                 "value": "__JUMP_URL__"
>               }
>             ]
>           }
>         ],
>         "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
>         "version": "1.4"
>       }
>     }
>   ]
> }
> ```

> **NG example** (contents not shown)
> Is it OK to register the Conductor notice definition "Conductor notification" with the contents above?

- The list must include all of the following items from "3.1 Item list". **Do not omit unset items; write "(not set)"**

| Item | What to show |
|---|---|
| Notice name (`notice_name`) | Value |
| Destination URL (`notice_url`) | Value (mask the confidential part; see below) |
| Header (`header`) | JSON (mask authentication tokens) |
| Message (`fields`) | In the table cell, write a summary of the items included (e.g., title, Conductor name, status), and **show the full JSON below the table in a code block, with line breaks and indentation (see "JSON formatting rules" below)** |
| PROXY URL / PORT | Value, or (not set) |
| Work confirmation URL (`fqdn`) | Value, or (not set) |
| Suppression start / end date and time | Value (`YYYY/MM/DD HH:MM:SS`), or (not set). If only one of them is specified, make it clear which one is not set |
| Remarks (`remarks`) | Value, or (not set) |

- **JSON formatting rules (display and registration of the message `fields`)**:
    - Write the message JSON shown in the list **with line breaks and indentation, not packed into one line**. A one-line JSON is hard to read and is not allowed
    - How to format: indent with 2 half-width spaces. Write each object key and each array element on its own line (as in the OK example)
    - Use the same formatted JSON string that was presented to the user as the `fields` value to register (so that the approved contents match the registered contents). Line breaks and indentation in the structure are valid JSON and do not affect the substitution of reserved variables
    - Line breaks inside string values are still expressed as `\n` (do not put actual newline characters)
- **Handling confidential information**: In the list, partially mask the query string of the destination URL (such as `sig=` or tokens) and authentication tokens in headers (e.g., `sig=******`). Also add a note that the full value entered by the user is what is actually registered
- **Values filled in automatically**: For items whose values the user did not specify and you filled in (e.g., set the header to `{"Content-Type": "application/json"}`, or completed the time of the suppression period), state this in the list
- If the user requests a change, present the updated list again and ask for confirmation again

#### Message preview (`display_html`)
JSON alone makes it hard to imagine how the actual notification will look, so **immediately before** the confirmation with the list, display a preview of the message (`fields`) in the chat area with the display-only tool `display_html`.

- **What to display**: An example of how the notification looks, matching the message (`fields`) JSON. The format (Adaptive Card, text, etc.) follows the content of the JSON
- **Display values as variable names**: Show reserved variables as they are, without substitution, such as `__CONDUCTOR_NAME__` and `__STATUS_ID__`. Do not insert sample values (they would be mistaken for an actual notification)
- **Draw faithfully to the JSON**: Reflect only the strings, structure, and attributes written in the JSON (heading size, color, order of items, etc.). Do not add decorations or items that are not written
- **Always add a note**: Near the preview, write "This is a display example created from the JSON structure. The actual display may differ depending on the destination service"
- **Do not display formats without a basis for rendering**: If you cannot judge the appearance, such as a custom JSON format whose display at the destination is unknown, do not force a preview; tell the user "This format cannot be previewed" and omit it. Never show a preview drawn by guesswork
- **Usage notes** (specifications of `display_html`):
    - It is a display-only tool. Do not use it for approval confirmation; confirmation is still done with `ask_user_choice`
    - `<script>`, event attributes, and external resources (images, CSS, and fonts from external URLs) cannot be used. Write styles inline
    - As a guide, keep the HTML passed at one time to about 3000 characters
    - Do not duplicate the preview content in the same form in the text response (Markdown). Keep the text side to a short introduction
- Even if a preview is shown, do not omit the confirmation with the list (include the list and the full JSON in the question text)
- If the message is modified, display the preview again after the modification

### 2.3 Registration
- As soon as the notice name is decided, check with `menu-filter` (menu: `conductor_notice_definition`) that no notice definition with the same notice name already exists (do not create duplicates). If it is a duplicate, have the user decide the name again before presenting the list
- Register one record in the menu `conductor_notice_definition` (`maintenance-all`, type="Register")
- For the validation performed at registration, see "4. Validation at registration"
- After registration, read the record back with `menu-filter` to confirm it, and report the result to the user

### 2.4 After registration
- Notifications are not sent yet. Guide the user to link it to a Conductor (setting `notice_info`)

## 3. Reference

### 3.1 Item list
| Item (REST name) | Description | Required |
|---|---|---|
| Conductor notice ID (`conductor_notice_id`) | Auto-numbered | - |
| Notice name (`notice_name`) | Name that identifies the notice definition | Yes |
| Destination URL (`notice_url`) | Must start with `http://` or `https://` | Yes |
| Header (`header`) | **JSON object format** (arrays are not allowed). Example: `{"Content-Type": "application/json"}` | Yes |
| Message (`fields`) | Request body sent to the destination. JSON format → "3.3" | Yes |
| PROXY URL (`proxy_url`) | Only when a proxy is required. Must start with `http://` or `https://` | - |
| PROXY PORT (`port_url`) | Only when a proxy is required | - |
| Work confirmation URL (`fqdn`) | Required when using `__JUMP_URL__` → "3.5" | - |
| Other (`other`) | **Discontinued item (invalid). It is not shown on the screen, and setting it has no effect. Do not ask the user about it and do not set it** | - |
| Suppression start / end date and time (`suppress_start` / `suppress_end`) | Period during which notifications are to be suppressed (`YYYY/MM/DD HH:MM:SS`). **Effective even if only one of them is specified.** Both specified: suppressed within the period from start to end / start only: from that date and time, **continues to be suppressed unless the setting is changed** (no end) / end only: suppressed up to that date and time. If neither is specified, nothing is suppressed | - |
| Remarks (`remarks`) | Free text | - |

### 3.2 Notice name (notice_name)
- **Required item**. Before deciding the message content, **ask the user for the notice name** (example: "Please tell me the name of this notice definition (example: Teams notification_for abnormal end)")
- The notice name identifies this notice definition. It is also the key of `notice_info` on the Conductor side, so use a clear name that does not duplicate other notice definitions
- If the user cannot decide, present candidates based on the destination service name and purpose and confirm. Do not decide automatically without confirmation
- It is different from the message title (below). However, only when you want to display the notice name in the message, it can be referenced with `__NOTICE_NAME__` (also confirm whether the user wants to display it)

### 3.3 Message (fields)
- This item sets the request body sent to the destination
- **Required**. It is validated with `json.loads` before registration, and registration fails if it is not valid JSON
- It must have a JSON structure accepted by the destination service (ITA does not restrict the format)
- ITA reserved variables (`__XXX__`) are replaced with their values by **simple string substitution** when the notification is executed
    - The message must be valid JSON before substitution, so always write reserved variables **inside a JSON string value** (inside double quotes)
    - Example: `"text": "Status: __STATUS_ID__"` (OK) / `"status": __STATUS_ID__` (NG: causes a JSON error before substitution; not allowed even when you want to pass a number)

#### Confirming the items to include in the message (template)
Before building the message, **present all the available reserved-variable items** and **ask the user** which items to include, their display labels, and their order.

- **Do not narrow the presentation to only some items.** Include every item in the table below in the question (the user cannot choose items they do not know about)
- **Required rule**: Always include the list of items (number, item name, contents) **inside the question itself (the `message` of the input form or the question text)**
    - Do not write only "choose from the list above" while leaving the list outside the question (or without showing the list) (see "Common rules for questions")
    - Even for a form that has the user enter numbers, put the correspondence between numbers and contents in the question text of the same form
- If a limit on the number of choices prevents showing them all at once, list all items with numbers in the question text and have the user choose by number
- If the user answers "up to you", include the items marked with Yes in the "Recommended" column. If the user answers "all", include everything in the table below
- If a value is not set, the reserved variable becomes an empty string

| # | Item to ask | Reserved variable used | Recommended | Notes |
|---|---|---|---|---|
| 1 | Title | (no reserved variable) | Yes | Title text shown at the beginning of the message. **Ask the user for the wording and write the answered string as is** (example: `[ITA Notice] Conductor execution result`). It is different from the notice name (`notice_name` / `__NOTICE_NAME__`); do not reuse the notice name as the title on your own |
| 2 | Conductor name | `__CONDUCTOR_NAME__` | Yes | Conductor instance name |
| 3 | Status | `__STATUS_ID__` | Yes | **The numeric status ID is output** (not the name). Ask the user whether to include the correspondence table in "3.4" in the message |
| 4 | Conductor instance ID | `__CONDUCTOR_INSTANCE_ID__` | Yes | |
| 5 | Start time | `__TIME_START__` | Yes | Empty string for statuses before start (such as reserved) |
| 6 | Execution user | `__EXECUTION_USER__` | Yes | |
| 7 | Work URL (URL of the Conductor work confirmation screen) | `__JUMP_URL__` | Yes | **Empty string if `fqdn` (work confirmation URL) is not set**. If this item is included, setting `fqdn` is required ("3.5") |
| 8 | Operation ID | `__OPERATION_ID__` | | |
| 9 | Operation name | `__OPERATION_NAME__` | | |
| 10 | End time | `__TIME_END__` | | Empty string for statuses before the end |
| 11 | Registration date and time | `__REGISTER_TIME__` | | |
| 12 | Reservation date and time | `__TIME_BOOK__` | | Empty string if it is not a reserved execution |
| 13 | Parent Conductor instance ID | `__PARENT_CONDUCTOR_INSTANCE_ID__` | | Empty string if there is no parent Conductor |
| 14 | Parent Conductor name | `__PARENT_CONDUCTOR_NAME__` | | Empty string if there is no parent Conductor |
| 15 | Top-level Conductor instance ID | `__TOP_CONDUCTOR_INSTANCE_ID__` | | |
| 16 | Top-level Conductor name | `__TOP_CONDUCTOR_NAME__` | | |
| 17 | Emergency stop flag | `__ABORT_EXECUTE_FLAG__` | | `0` = no emergency stop, `1` = an emergency stop was issued. Empty string if not set |
| 18 | Remarks | `__NOTE__` | | Remarks of the Conductor instance |
| 19 | Notice name | `__NOTICE_NAME__` | | Notice name of this notice definition. Different from the title |

Example questions:

**OK example** (the list is included in the question)
> Please tell me the items to include in the Conductor notification message (multiple selections allowed; you can answer by number).
>
> **Basic (recommended)**
> 1. Title (text to show at the beginning of the message; different from the notice name)
> 2. Conductor name
> 3. Status
> 4. Conductor instance ID
> 5. Start time
> 6. Execution user
> 7. Work URL (URL of the Conductor work confirmation screen)
>
> **Operation and date/time**
> 8. Operation ID
> 9. Operation name
> 10. End time
> 11. Registration date and time
> 12. Reservation date and time
>
> **Parent / top-level Conductor**
> 13. Parent Conductor instance ID
> 14. Parent Conductor name
> 15. Top-level Conductor instance ID
> 16. Top-level Conductor name
>
> **Others**
> 17. Emergency stop flag
> 18. Remarks
> 19. Notice name
>
> You can also answer "up to you" (1 to 7) or "all". If you have preferences for the display label or order of each item, please tell me as well.

**NG example** (the contents of the numbers are unknown)
> Please choose the items to include in the message from the list above.
> Enter the numbers separated by commas (example: 1,2,3).

- In the NG example, the "list above" is not actually displayed, so it is unclear what the numbers refer to

#### How to build the message (fields)
- ITA does not decide the body format (Teams card format, Slack Block Kit, plain text, etc.). As long as it is valid JSON, you can use whatever format the destination accepts
- Procedure:
    1. Confirm with the user the destination service and the JSON specification that service expects (official documentation or samples)
    2. Following the specification the user presented, embed the confirmed items with reserved variables in the string values
    3. If the specification is unknown, present the `{"text": "..."}` below as a **tentative proposal** and ask the user to check whether the destination accepts it (if not, confirm the specification again)
- The basic form is to combine the confirmed items, with labels, into a single string
- Format the JSON with line breaks and indentation both when presenting it to the user and when registering it (see "JSON formatting rules" in "2.2 Confirmation before registration"). The tentative proposal below is written on one line for explanation only; in practice, follow this formatting rule

**Tentative proposal (simple text-only format, including all items)**
- Some destinations may not accept it or may not display it as expected (example: Webhooks dedicated to the Teams card format). This is only an example.
```json
{"text": "[ITA Notice] Conductor execution result\nConductor name: __CONDUCTOR_NAME__\nStatus: __STATUS_ID__\nConductor instance ID: __CONDUCTOR_INSTANCE_ID__\nStart time: __TIME_START__\nExecution user: __EXECUTION_USER__\nWork URL: __JUMP_URL__"}
```
- Express line breaks as `\n` in the JSON string (do not put actual newline characters)
- If a reserved variable value contains characters with special meaning in JSON such as `"` or `\`, the JSON after substitution may break (Conductor name, execution user, etc.). Suspect this when the destination returns an error

### 3.4 Status ID (`__STATUS_ID__`)
| ID | Status |
|---|---|
| 3 | Running |
| 4 | Running (delayed) |
| 5 | Paused |
| 6 | Completed |
| 7 | Completed (abnormal) |
| 8 | Completed (warning) |
| 9 | Emergency stop |
| 10 | Reservation cancelled |
| 11 | Unexpected error |

### 3.5 Work confirmation URL (fqdn) and work URL (`__JUMP_URL__`)
- Set the FQDN of ITA (example: `http://localhost:38000`) in `fqdn`. Confirm the URL the user uses to open ITA in a browser (a host name and port reachable from outside)
    - It must start with `http://` or `https://` (otherwise a registration error occurs)
    - A trailing `/` is optional
- If `fqdn` is empty, `__JUMP_URL__` becomes an empty string (not an error)
- Format of the output URL: `{fqdn}/{organization_id}/workspaces/{workspace_id}/ita/?menu=conductor_confirmation&conductor_instance_id={Conductor instance ID}`

## 4. Validation at registration
When a notice definition is registered, updated, or restored, the following checks are performed (not performed when discarding).
- `notice_url`, `proxy_url`, `fqdn`: If a value is present, it must start with `http://` or `https://`
- `header`: Must be a JSON object
- `fields`: Must be valid JSON

## 5. Notification log
- Notification results are recorded in the notification log of the Conductor instance
```json
[
  {
    "conductor_status_id": "3",
    "exec_time": "2023/07/05 16:29:50",
    "result": [
      {
        "notice_name": "test",
        "notice_info": ["3","4","5"],
        "status_code": 200,
        "response.headers": {},
        "response.text": "1"
      }
    ]
  }
]
```
- On failure, `status_code` is the error code (example: 400), `response.text` contains the error details, and `err_type` (example: `HTTPError`) is added

## 6. Troubleshooting
| Symptom | What to check |
|---|---|
| Notification is not sent | Whether it is within the suppression period / whether the notice name and status ID are set in the `notice_info` of the Conductor (see `tool-reference/ita_conductor.md`) / whether the Conductor was executed after the setting |
| `__JUMP_URL__` is empty | `fqdn` is not set |
| Error at the destination | `status_code` and `response.text` in the notification log / whether the body format matches the destination's specification / authentication information in the header |
| JSON breaks after substitution | Whether the Conductor name, remarks, etc. contain `"` or `\` |

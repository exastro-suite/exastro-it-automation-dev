# conductor tool reference
Create and execute Movements that run on various ITA drivers through combinations of sequential, parallel, and conditional branching flows.

## general attention for conductor control
When you want to reference the contents of a Conductor, use the tool `get_conductor_class` to investigate the Conductor's structure.

## Attention for creating new conductor_data
Prioritize these instructions over sample values for the following items:
  - Set the contents of `config` as follows:
    - edgeNumber: The total number of lines (elements containing `"type": "edge"`) in the Conductor plus 1
    - nodeNumber: The total number of nodes (elements with keys like `"node-N"`) in the Conductor plus 1
    - terminalNumber: The total number of terminals (elements containing `"type": "in"` or `"type": "out"`) in the Conductor plus 1
  - Set the x-coordinate of each node as follows:
    - For each line, let L be the outNode side (the left/earlier node) and R be the inNode side (the right/later node).
    - R's x = L's x + spacing, determined by the following formula.
        - If L's `type` is `movement`: (250 + the character length of `movement_name` × 15), floored at 350 if it falls below 350, and capped at 600 if it exceeds 600.
        - If L's `type` is `call`: (250 + the character length of `call_conductor_name` × 15), floored at 350 if it falls below 350, and capped at 600 if it exceeds 600.
        - If L's `type` is `start`, `end`, `pause`, `parallel-branch`, `merge`, `conditional-branch`, or `status-file-branch`: 300.
    - The x-coordinates in the example JSON below do not follow this rule; prioritize this rule over them.

## Attention for notice settings (registering Conductor notifications)
The setting that sends notifications to external services when the work status of a Conductor changes is made in `conductor.notice_info` of `conductor_data`.
`notice_info` links notice definitions already registered in the Conductor notice definition (menu `conductor_notice_definition`) to the Conductor for each status.
For registering the notice definition itself and details of its items, refer to `menu-reference/conductor_notice_definition.md` with `get-document`.

### Format of notice_info
- The key is the notice name (`notice_name`) of the notice definition, and the value is a list of target status IDs (**strings**). Multiple notice definitions can be set
- Use an empty `{}` when no notification is needed
- For a sample, see `Minimal conductor_data Example using notice_info`
```json
"notice_info": {
    "Teams_notice_for_abnormal_end": ["7", "8", "9", "11"],
    "Slack_notice_for_normal_use": ["3", "6"]
}
```
- Status IDs (IDs that can be specified in the values of `notice_info`):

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

- If the notice name does not exist (including discarded ones) or the status ID does not exist, an error occurs at registration or update

### Procedure for registering notifications (common to setting on a new Conductor and adding to an existing Conductor)
1. **Check the notice definitions**: Use `menu-filter` (menu: `conductor_notice_definition`, with `discard` = `0`) to get the registered notice definitions, and present the candidate notice names to the user
    - If the desired destination does not exist, register the notice definition first (see `menu-reference/conductor_notice_definition.md`). Never specify a notice name that does not exist in `notice_info`
2. **Confirm the statuses to notify**: Ask the user at which statuses to notify (multiple allowed). Present the "Status IDs" table above to the user as is
    - Examples: to learn about abnormalities → candidates 7, 8, 9, 11 / completion only → 6, 7, 8, 9. Including running (3, 4) also sends notifications at start and when delayed
3. **Get the target Conductor** (when adding to an existing Conductor): Get the current definition with `get_conductor_class`. If multiple targets match, confirm with the user
4. **Edit `notice_info`**: Set a list of status IDs in `conductor.notice_info` with the notice name as the key
    - If `notice_info` is already set, add or change entries while keeping the existing settings (do not erase them by overwriting)
    - Keep everything other than `notice_info` (nodes, lines, `last_update_date_time`, etc.) exactly as obtained
5. **Confirm before updating**: Following "Confirmation before update-conductor / create-conductor" below, summarize the `notice_info` diff (additions, removals, and status changes for each notice name) and obtain the user's approval before running `update-conductor` (`create-conductor` for a new one)
6. **Report the result**: Tell the user what was registered (notice name × status)

### Notes
- The configured notifications take effect **from Conductors executed after the setting**. The notice definitions at the time of execution (instance creation) are held by the instance, so they may not be reflected in instances that have already been executed or reserved
- If notifications do not arrive, check the notice definition side (suppression period, destination URL, headers, message) and the notification log of the Conductor instance (`status_code`, `response.text`)
- If the user has not brought up notifications, do not set or change `notice_info` without confirmation


## Minimal conductor_data Example
```json
{
    "conductor": {
        "conductor_name": "sample conductor",
        "grid_snap": true,
        "id": "auto-increment id of conductor",
        "last_update_date_time": "2026/12/31 23:59:59.000000",
        "movement_white_space": "wrap",
        "movement_width": "auto",
        "note": null,
        "notice_info": {}
    },
    "config": {
        "edgeNumber": 3,
        "editorVersion": "2.0.0",
        "nodeNumber": 4,
        "terminalNumber": 5
    },
    "line-1": {
        "id": "line-1",
        "inNode": "node-3",
        "inTerminal": "terminal-3",
        "outNode": "node-1",
        "outTerminal": "terminal-1",
        "type": "edge"
    },
    "line-2": {
        "id": "line-2",
        "inNode": "node-2",
        "inTerminal": "terminal-2",
        "outNode": "node-3",
        "outTerminal": "terminal-4",
        "type": "edge"
    },
    "node-1": {
        "h": 58,
        "id": "node-1",
        "terminal": {
            "terminal-1": {
                "edge": "line-1",
                "id": "terminal-1",
                "targetNode": "node-3",
                "type": "out",
                "x": 7781,
                "y": 8000
            }
        },
        "type": "start",
        "w": 198.194,
        "x": 7600,
        "y": 7971.3335
    },
    "node-2": {
        "end_type": "6",
        "h": 58,
        "id": "node-2",
        "terminal": {
            "terminal-2": {
                "edge": "line-2",
                "id": "terminal-2",
                "targetNode": "node-3",
                "type": "in",
                "x": 8218,
                "y": 8000
            }
        },
        "type": "end",
        "w": 198.194,
        "x": 8200.917000000001,
        "y": 7971.3335
    },
    "node-3": {
        "h": 58,
        "id": "node-3",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-3": {
                "edge": "line-1",
                "id": "terminal-3",
                "targetNode": "node-1",
                "type": "in",
                "x": 7917,
                "y": 8000
            },
            "terminal-4": {
                "edge": "line-2",
                "id": "terminal-4",
                "targetNode": "node-2",
                "type": "out",
                "x": 8127,
                "y": 8000
            }
        },
        "type": "movement",
        "w": 244.417,
        "x": 7900,
        "y": 7971
    }
}
```

## Minimal conductor_data Example using notice_info
```json
{
    "conductor": {
        "conductor_name": "sample conductor",
        "grid_snap": true,
        "id": "auto-increment id of conductor",
        "last_update_date_time": "2026/12/31 23:59:59.000000",
        "movement_white_space": "wrap",
        "movement_width": "auto",
        "note": null,
        "notice_info": {
            "Teams_notice_for_abnormal_end": ["7", "8", "9", "11"],
            "Slack_notice_for_normal_use": ["3", "6"]
        }
    },
    "config": {
        "edgeNumber": 3,
        "editorVersion": "2.0.0",
        "nodeNumber": 4,
        "terminalNumber": 5
    },
    "line-1": {
        "id": "line-1",
        "inNode": "node-3",
        "inTerminal": "terminal-3",
        "outNode": "node-1",
        "outTerminal": "terminal-1",
        "type": "edge"
    },
    "line-2": {
        "id": "line-2",
        "inNode": "node-2",
        "inTerminal": "terminal-2",
        "outNode": "node-3",
        "outTerminal": "terminal-4",
        "type": "edge"
    },
    "node-1": {
        "h": 58,
        "id": "node-1",
        "terminal": {
            "terminal-1": {
                "edge": "line-1",
                "id": "terminal-1",
                "targetNode": "node-3",
                "type": "out",
                "x": 7781,
                "y": 8000
            }
        },
        "type": "start",
        "w": 198.194,
        "x": 7600,
        "y": 7971.3335
    },
    "node-2": {
        "end_type": "6",
        "h": 58,
        "id": "node-2",
        "terminal": {
            "terminal-2": {
                "edge": "line-2",
                "id": "terminal-2",
                "targetNode": "node-3",
                "type": "in",
                "x": 8218,
                "y": 8000
            }
        },
        "type": "end",
        "w": 198.194,
        "x": 8200.917000000001,
        "y": 7971.3335
    },
    "node-3": {
        "h": 58,
        "id": "node-3",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-3": {
                "edge": "line-1",
                "id": "terminal-3",
                "targetNode": "node-1",
                "type": "in",
                "x": 7917,
                "y": 8000
            },
            "terminal-4": {
                "edge": "line-2",
                "id": "terminal-4",
                "targetNode": "node-2",
                "type": "out",
                "x": 8127,
                "y": 8000
            }
        },
        "type": "movement",
        "w": 244.417,
        "x": 7900,
        "y": 7971
    }
}
```

## Minimal conductor_data Example using Conductor pause
```json
{
    "conductor": {
        "conductor_name": "sample conductor",
        "grid_snap": true,
        "id": "auto-increment id of conductor",
        "last_update_date_time": "2026/12/31 23:59:59.000000",
        "movement_white_space": "wrap",
        "movement_width": "auto",
        "note": null,
        "notice_info": {}
    },
    "config": {
        "edgeNumber": 5,
        "editorVersion": "2.0.0",
        "nodeNumber": 6,
        "terminalNumber": 9
    },
    "line-1": {
        "id": "line-1",
        "inNode": "node-3",
        "inTerminal": "terminal-3",
        "outNode": "node-1",
        "outTerminal": "terminal-1",
        "type": "edge"
    },
    "line-2": {
        "id": "line-2",
        "inNode": "node-5",
        "inTerminal": "terminal-7",
        "outNode": "node-3",
        "outTerminal": "terminal-4",
        "type": "edge"
    },
    "line-3": {
        "id": "line-3",
        "inNode": "node-4",
        "inTerminal": "terminal-5",
        "outNode": "node-5",
        "outTerminal": "terminal-8",
        "type": "edge"
    },
    "line-4": {
        "id": "line-4",
        "inNode": "node-2",
        "inTerminal": "terminal-2",
        "outNode": "node-4",
        "outTerminal": "terminal-6",
        "type": "edge"
    },
    "node-1": {
        "h": 58,
        "id": "node-1",
        "terminal": {
            "terminal-1": {
                "edge": "line-1",
                "id": "terminal-1",
                "targetNode": "node-3",
                "type": "out",
                "x": 7331,
                "y": 8000
            }
        },
        "type": "start",
        "w": 198.194,
        "x": 7150,
        "y": 7971
    },
    "node-2": {
        "end_type": "6",
        "h": 58,
        "id": "node-2",
        "terminal": {
            "terminal-2": {
                "edge": "line-4",
                "id": "terminal-2",
                "targetNode": "node-4",
                "type": "in",
                "x": 8217,
                "y": 8000
            }
        },
        "type": "end",
        "w": 198.194,
        "x": 8200,
        "y": 7971
    },
    "node-3": {
        "h": 58,
        "id": "node-3",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-3": {
                "edge": "line-1",
                "id": "terminal-3",
                "targetNode": "node-1",
                "type": "in",
                "x": 7417,
                "y": 8000
            },
            "terminal-4": {
                "edge": "line-2",
                "id": "terminal-4",
                "targetNode": "node-5",
                "type": "out",
                "x": 7641,
                "y": 8000
            }
        },
        "type": "movement",
        "w": 257.778,
        "x": 7400,
        "y": 7971
    },
    "node-4": {
        "h": 58,
        "id": "node-4",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-5": {
                "edge": "line-3",
                "id": "terminal-5",
                "targetNode": "node-5",
                "type": "in",
                "x": 7917,
                "y": 8000
            },
            "terminal-6": {
                "edge": "line-4",
                "id": "terminal-6",
                "targetNode": "node-2",
                "type": "out",
                "x": 8141,
                "y": 8000
            }
        },
        "type": "movement",
        "w": 257.778,
        "x": 7900,
        "y": 7971
    },
    "node-5": {
        "h": 34,
        "id": "node-5",
        "terminal": {
            "terminal-7": {
                "edge": "line-2",
                "id": "terminal-7",
                "targetNode": "node-3",
                "type": "in",
                "x": 7717,
                "y": 8000
            },
            "terminal-8": {
                "edge": "line-3",
                "id": "terminal-8",
                "targetNode": "node-4",
                "type": "out",
                "x": 7848,
                "y": 8000
            }
        },
        "type": "pause",
        "w": 164.708,
        "x": 7700,
        "y": 7983
    }
}
```

## Minimal conductor_data Example using Conductor call
```json
{
    "conductor": {
        "conductor_name": "sample conductor",
        "grid_snap": true,
        "id": "auto-increment id of conductor",
        "last_update_date_time": "2026/12/31 23:59:59.000000",
        "movement_white_space": "wrap",
        "movement_width": "auto",
        "note": null,
        "notice_info": {}
    },
    "config": {
        "edgeNumber": 3,
        "editorVersion": "2.0.0",
        "nodeNumber": 4,
        "terminalNumber": 5
    },
    "line-1": {
        "id": "line-1",
        "inNode": "node-3",
        "inTerminal": "terminal-3",
        "outNode": "node-1",
        "outTerminal": "terminal-1",
        "type": "edge"
    },
    "line-2": {
        "id": "line-2",
        "inNode": "node-2",
        "inTerminal": "terminal-2",
        "outNode": "node-3",
        "outTerminal": "terminal-4",
        "type": "edge"
    },
    "node-1": {
        "h": 58,
        "id": "node-1",
        "terminal": {
            "terminal-1": {
                "edge": "line-1",
                "id": "terminal-1",
                "targetNode": "node-3",
                "type": "out",
                "x": 7781,
                "y": 8000
            }
        },
        "type": "start",
        "w": 198.194,
        "x": 7600,
        "y": 7971.3335
    },
    "node-2": {
        "end_type": "6",
        "h": 58,
        "id": "node-2",
        "terminal": {
            "terminal-2": {
                "edge": "line-2",
                "id": "terminal-2",
                "targetNode": "node-3",
                "type": "in",
                "x": 8218,
                "y": 8000
            }
        },
        "type": "end",
        "w": 198.194,
        "x": 8200.917000000001,
        "y": 7971.3335
    },
    "node-3": {
        "call_conductor_id": "auto-increment id of conductor",
        "call_conductor_name": "sample conductor called",
        "h": 58,
        "id": "node-3",
        "operation_id": null,
        "skip_flag": 0,
        "terminal": {
            "terminal-3": {
                "edge": "line-1",
                "id": "terminal-3",
                "targetNode": "node-1",
                "type": "in",
                "x": 7917,
                "y": 8000
            },
            "terminal-4": {
                "edge": "line-2",
                "id": "terminal-4",
                "targetNode": "node-2",
                "type": "out",
                "x": 8127,
                "y": 8000
            }
        },
        "type": "call",
        "w": 244.417,
        "x": 7900,
        "y": 7971
    }
}
```

## Minimal parallel exection conductor_data Example
```json
{
    "conductor": {
        "conductor_name": "sample conductor",
        "grid_snap": true,
        "id": "auto-increment id of conductor",
        "last_update_date_time": "2026/12/31 23:59:59.000000",
        "movement_white_space": "wrap",
        "movement_width": "auto",
        "note": null,
        "notice_info": {}
    },
    "config": {
        "edgeNumber": 7,
        "editorVersion": "2.0.0",
        "nodeNumber": 7,
        "terminalNumber": 13
    },
    "line-1": {
        "id": "line-1",
        "inNode": "node-4",
        "inTerminal": "terminal-5",
        "outNode": "node-1",
        "outTerminal": "terminal-1",
        "type": "edge"
    },
    "line-2": {
        "id": "line-2",
        "inNode": "node-3",
        "inTerminal": "terminal-3",
        "outNode": "node-4",
        "outTerminal": "terminal-6",
        "type": "edge"
    },
    "line-3": {
        "id": "line-3",
        "inNode": "node-5",
        "inTerminal": "terminal-8",
        "outNode": "node-3",
        "outTerminal": "terminal-4",
        "type": "edge"
    },
    "line-4": {
        "id": "line-4",
        "inNode": "node-2",
        "inTerminal": "terminal-2",
        "outNode": "node-5",
        "outTerminal": "terminal-10",
        "type": "edge"
    },
    "line-5": {
        "id": "line-5",
        "inNode": "node-6",
        "inTerminal": "terminal-11",
        "outNode": "node-4",
        "outTerminal": "terminal-7",
        "type": "edge"
    },
    "line-6": {
        "id": "line-6",
        "inNode": "node-5",
        "inTerminal": "terminal-9",
        "outNode": "node-6",
        "outTerminal": "terminal-12",
        "type": "edge"
    },
    "node-1": {
        "h": 58,
        "id": "node-1",
        "terminal": {
            "terminal-1": {
                "edge": "line-1",
                "id": "terminal-1",
                "targetNode": "node-4",
                "type": "out",
                "x": 7642,
                "y": 8000
            }
        },
        "type": "start",
        "w": 198.194,
        "x": 7461,
        "y": 7971.3335
    },
    "node-2": {
        "end_type": "6",
        "h": 58,
        "id": "node-2",
        "terminal": {
            "terminal-2": {
                "edge": "line-4",
                "id": "terminal-2",
                "targetNode": "node-5",
                "type": "in",
                "x": 8467,
                "y": 8000
            }
        },
        "type": "end",
        "w": 198.194,
        "x": 8450,
        "y": 7971
    },
    "node-3": {
        "h": 58,
        "id": "node-3",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-3": {
                "edge": "line-2",
                "id": "terminal-3",
                "targetNode": "node-4",
                "type": "in",
                "x": 7917,
                "y": 7950
            },
            "terminal-4": {
                "edge": "line-3",
                "id": "terminal-4",
                "targetNode": "node-5",
                "type": "out",
                "x": 8127,
                "y": 7950
            }
        },
        "type": "movement",
        "w": 244.417,
        "x": 7900,
        "y": 7921
    },
    "node-4": {
        "h": 116,
        "id": "node-4",
        "terminal": {
            "terminal-5": {
                "edge": "line-1",
                "id": "terminal-5",
                "targetNode": "node-1",
                "type": "in",
                "x": 7717,
                "y": 7997
            },
            "terminal-6": {
                "case": 1,
                "edge": "line-2",
                "id": "terminal-6",
                "targetNode": "node-3",
                "type": "out",
                "x": 7817,
                "y": 7956
            },
            "terminal-7": {
                "case": 2,
                "edge": "line-5",
                "id": "terminal-7",
                "targetNode": "node-6",
                "type": "out",
                "x": 7817,
                "y": 8038
            }
        },
        "type": "parallel-branch",
        "w": 134,
        "x": 7700,
        "y": 7939.4445
    },
    "node-5": {
        "h": 116,
        "id": "node-5",
        "terminal": {
            "terminal-10": {
                "edge": "line-4",
                "id": "terminal-10",
                "targetNode": "node-2",
                "type": "out",
                "x": 8393,
                "y": 7997
            },
            "terminal-8": {
                "case": 1,
                "edge": "line-3",
                "id": "terminal-8",
                "targetNode": "node-3",
                "type": "in",
                "x": 8217,
                "y": 7956
            },
            "terminal-9": {
                "case": 2,
                "edge": "line-6",
                "id": "terminal-9",
                "targetNode": "node-6",
                "type": "in",
                "x": 8217,
                "y": 8038
            }
        },
        "type": "merge",
        "w": 210.125,
        "x": 8200,
        "y": 7939.4445
    },
    "node-6": {
        "h": 58,
        "id": "node-6",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-11": {
                "edge": "line-5",
                "id": "terminal-11",
                "targetNode": "node-4",
                "type": "in",
                "x": 7917,
                "y": 8050
            },
            "terminal-12": {
                "edge": "line-6",
                "id": "terminal-12",
                "targetNode": "node-5",
                "type": "out",
                "x": 8127,
                "y": 8050
            }
        },
        "type": "movement",
        "w": 244.417,
        "x": 7900,
        "y": 8021
    }
}
```

## Minimal conductor_data Example using conditional branch
```json
{
    "conductor": {
        "conductor_name": "sample conductor",
        "grid_snap": true,
        "id": "auto-increment id of conductor",
        "last_update_date_time": "2026/12/31 23:59:59.000000",
        "movement_white_space": "wrap",
        "movement_width": "auto",
        "note": null,
        "notice_info": {}
    },
    "config": {
        "edgeNumber": 6,
        "editorVersion": "2.0.0",
        "nodeNumber": 7,
        "terminalNumber": 14
    },
    "line-1": {
        "id": "line-1",
        "inNode": "node-4",
        "inTerminal": "terminal-9",
        "outNode": "node-1",
        "outTerminal": "terminal-1",
        "type": "edge"
    },
    "line-2": {
        "id": "line-2",
        "inNode": "node-3",
        "inTerminal": "terminal-6",
        "outNode": "node-4",
        "outTerminal": "terminal-10",
        "type": "edge"
    },
    "line-3": {
        "id": "line-3",
        "inNode": "node-5",
        "inTerminal": "terminal-11",
        "outNode": "node-3",
        "outTerminal": "terminal-7",
        "type": "edge"
    },
    "line-4": {
        "id": "line-4",
        "inNode": "node-2",
        "inTerminal": "terminal-2",
        "outNode": "node-5",
        "outTerminal": "terminal-12",
        "type": "edge"
    },
    "line-5": {
        "id": "line-5",
        "inNode": "node-6",
        "inTerminal": "terminal-13",
        "outNode": "node-3",
        "outTerminal": "terminal-8",
        "type": "edge"
    },
    "node-1": {
        "h": 58,
        "id": "node-1",
        "terminal": {
            "terminal-1": {
                "edge": "line-1",
                "id": "terminal-1",
                "targetNode": "node-4",
                "type": "out",
                "x": 7642,
                "y": 8000
            }
        },
        "type": "start",
        "w": 198.194,
        "x": 7461,
        "y": 7971.3335
    },
    "node-2": {
        "end_type": "6",
        "h": 58,
        "id": "node-2",
        "terminal": {
            "terminal-2": {
                "edge": "line-4",
                "id": "terminal-2",
                "targetNode": "node-5",
                "type": "in",
                "x": 8567,
                "y": 7950
            }
        },
        "type": "end",
        "w": 198.194,
        "x": 8550,
        "y": 7921
    },
    "node-3": {
        "h": 119.556,
        "id": "node-3",
        "terminal": {
            "terminal-6": {
                "edge": "line-2",
                "id": "terminal-6",
                "targetNode": "node-4",
                "type": "in",
                "x": 8017,
                "y": 7997
            },
            "terminal-7": {
                "case": 1,
                "condition": [
                    "5"
                ],
                "edge": "line-3",
                "id": "terminal-7",
                "targetNode": "node-5",
                "type": "out",
                "x": 8193,
                "y": 7956
            },
            "terminal-8": {
                "case": 2,
                "condition": [
                    "9999"
                ],
                "edge": "line-5",
                "id": "terminal-8",
                "targetNode": "node-6",
                "type": "out",
                "x": 8193,
                "y": 8039
            }
        },
        "type": "conditional-branch",
        "w": 209.542,
        "x": 8000,
        "y": 7937.6665
    },
    "node-4": {
        "h": 58,
        "id": "node-4",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-10": {
                "edge": "line-2",
                "id": "terminal-10",
                "targetNode": "node-3",
                "type": "out",
                "x": 7927,
                "y": 8000
            },
            "terminal-9": {
                "edge": "line-1",
                "id": "terminal-9",
                "targetNode": "node-1",
                "type": "in",
                "x": 7717,
                "y": 8000
            }
        },
        "type": "movement",
        "w": 244.417,
        "x": 7700,
        "y": 7971
    },
    "node-5": {
        "h": 58,
        "id": "node-5",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-11": {
                "edge": "line-3",
                "id": "terminal-11",
                "targetNode": "node-3",
                "type": "in",
                "x": 8267,
                "y": 7950
            },
            "terminal-12": {
                "edge": "line-4",
                "id": "terminal-12",
                "targetNode": "node-2",
                "type": "out",
                "x": 8477,
                "y": 7950
            }
        },
        "type": "movement",
        "w": 244.417,
        "x": 8250,
        "y": 7921
    },
    "node-6": {
        "end_type": "6",
        "h": 58,
        "id": "node-6",
        "terminal": {
            "terminal-13": {
                "edge": "line-5",
                "id": "terminal-13",
                "targetNode": "node-3",
                "type": "in",
                "x": 8567,
                "y": 8050
            }
        },
        "type": "end",
        "w": 198.194,
        "x": 8550,
        "y": 8021
    }
}
```

## Minimal conductor_data Example using status file branch
```json
{
    "conductor": {
        "conductor_name": "sample conductor",
        "grid_snap": true,
        "id": "auto-increment id of conductor",
        "last_update_date_time": "2026/12/31 23:59:59.000000",
        "movement_white_space": "wrap",
        "movement_width": "auto",
        "note": null,
        "notice_info": {}
    },
    "config": {
        "edgeNumber": 6,
        "editorVersion": "2.0.0",
        "nodeNumber": 7,
        "terminalNumber": 11
    },
    "line-1": {
        "id": "line-1",
        "inNode": "node-4",
        "inTerminal": "terminal-6",
        "outNode": "node-1",
        "outTerminal": "terminal-1",
        "type": "edge"
    },
    "line-2": {
        "id": "line-2",
        "inNode": "node-3",
        "inTerminal": "terminal-3",
        "outNode": "node-4",
        "outTerminal": "terminal-7",
        "type": "edge"
    },
    "line-3": {
        "id": "line-3",
        "inNode": "node-5",
        "inTerminal": "terminal-8",
        "outNode": "node-3",
        "outTerminal": "terminal-4",
        "type": "edge"
    },
    "line-4": {
        "id": "line-4",
        "inNode": "node-2",
        "inTerminal": "terminal-2",
        "outNode": "node-3",
        "outTerminal": "terminal-5",
        "type": "edge"
    },
    "line-5": {
        "id": "line-5",
        "inNode": "node-6",
        "inTerminal": "terminal-10",
        "outNode": "node-5",
        "outTerminal": "terminal-9",
        "type": "edge"
    },
    "node-1": {
        "h": 58,
        "id": "node-1",
        "terminal": {
            "terminal-1": {
                "edge": "line-1",
                "id": "terminal-1",
                "targetNode": "node-4",
                "type": "out",
                "x": 7581,
                "y": 8000
            }
        },
        "type": "start",
        "w": 198.194,
        "x": 7400,
        "y": 7971
    },
    "node-2": {
        "end_type": "6",
        "h": 58,
        "id": "node-2",
        "terminal": {
            "terminal-2": {
                "edge": "line-4",
                "id": "terminal-2",
                "targetNode": "node-3",
                "type": "in",
                "x": 8617,
                "y": 8050
            }
        },
        "type": "end",
        "w": 198.194,
        "x": 8600,
        "y": 8021
    },
    "node-3": {
        "h": 164,
        "id": "node-3",
        "terminal": {
            "terminal-3": {
                "edge": "line-2",
                "id": "terminal-3",
                "targetNode": "node-4",
                "type": "in",
                "x": 7967,
                "y": 7997
            },
            "terminal-4": {
                "case": 1,
                "condition": [
                    "SAMPLE"
                ],
                "edge": "line-3",
                "id": "terminal-4",
                "targetNode": "node-5",
                "type": "out",
                "x": 8243,
                "y": 7944
            },
            "terminal-5": {
                "case": "else",
                "edge": "line-4",
                "id": "terminal-5",
                "targetNode": "node-2",
                "type": "out",
                "x": 8243,
                "y": 8050
            }
        },
        "type": "status-file-branch",
        "w": 310,
        "x": 7950,
        "y": 7915.4445
    },
    "node-4": {
        "h": 58,
        "id": "node-4",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-6": {
                "edge": "line-1",
                "id": "terminal-6",
                "targetNode": "node-1",
                "type": "in",
                "x": 7667,
                "y": 8000
            },
            "terminal-7": {
                "edge": "line-2",
                "id": "terminal-7",
                "targetNode": "node-3",
                "type": "out",
                "x": 7891,
                "y": 8000
            }
        },
        "type": "movement",
        "w": 257.778,
        "x": 7650,
        "y": 7971
    },
    "node-5": {
        "h": 58,
        "id": "node-5",
        "movement_id": "auto increment id of movement",
        "movement_name": "sample movement",
        "operation_id": null,
        "orchestra_id": "1",
        "skip_flag": 0,
        "terminal": {
            "terminal-8": {
                "edge": "line-3",
                "id": "terminal-8",
                "targetNode": "node-3",
                "type": "in",
                "x": 8317,
                "y": 7950
            },
            "terminal-9": {
                "edge": "line-5",
                "id": "terminal-9",
                "targetNode": "node-6",
                "type": "out",
                "x": 8541,
                "y": 7950
            }
        },
        "type": "movement",
        "w": 257.778,
        "x": 8300,
        "y": 7921
    },
    "node-6": {
        "end_type": "6",
        "h": 58,
        "id": "node-6",
        "terminal": {
            "terminal-10": {
                "edge": "line-5",
                "id": "terminal-10",
                "targetNode": "node-5",
                "type": "in",
                "x": 8617,
                "y": 7950
            }
        },
        "type": "end",
        "w": 198.194,
        "x": 8600,
        "y": 7921
    }
}
```

## Confirmation before update-conductor / create-conductor
Before calling `update-conductor` (or `create-conductor`), always ask the user for
approval with `ask_user_choice`, following the rules below.

1. Build a diff between the current and new conductor_data
   - Compare the current definition (if `conductor_class_edit` can't be read, use the
     `conductor_class` returned by `get-conductor-instance`) with the new conductor_data,
     and pick out only the changed items:
     - conductor_name / note / notice_info (for notice_info, show notice_name × status)
     - movements added, removed, or replaced on each node (show movement_name)
     - changes to the per-node operation_id / skip_flag / note
     - added or removed branches, merges, or lines (structure changes)
     - end_type
   - Do not list unchanged items one by one. Group them into a single line such as
     "everything else unchanged".

2. Put a short summary in the `question` of `ask_user_choice`
   - Keep the question to about 3–5 lines, in the format "change target + up to 3 key changes".
   - Example:
     "Update Conductor 'sample_conductor_name_before' with the following:
       ・Name → sample_conductor_name_after
       ・node-3 Movement: movement_name_before → movement_name_after
      All other configurations remain unchanged. Proceed with update?"
   - When creating a new Conductor, a structure diagram is already shown with `display_html`, so there is no need to summarize the structure.

3. Spell out irreversible effects or risks
   - If any of the following apply, add one line about them to the question:
     - it is an overwrite, so the original content is lost
     - the base definition is older than the latest one (e.g. last_update_date_time is
       newer than the base execution)
     - nodes or lines are deleted

4. For large changes, show the structure diagram before confirming
   - Only when the structure changes (e.g. 3+ nodes added/removed, or a branch added),
     show a before/after diagram of the flow with `display_html` before calling
     `ask_user_choice`.


## Attention for execution of conductor
- Although `conductor_data` in the Request Body is optional, you must always send the value of `Setting` (in JSON format) that the target Conductor has.
- After using the tool `execute-conductor`, notify the user that Conductor processing has started. Then, based on the issued `conductor_instance_id`, call the tool `get-conductor-instance` as menu `conductor_confirmation` yourself at 5-second intervals to track the work execution status and disclose the situation to the user.

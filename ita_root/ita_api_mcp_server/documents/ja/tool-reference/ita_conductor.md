# conductor tool reference
ITAの各種ドライバーで動作するMovementを、連続や並列、条件分岐を通り抜ける組み合わせで作成・実行します。

## general attention for conductor control
Conductorの内容を参照したい場合にはツール`get_conductor_class`を使用して、Conductorの構造を調査してください。

## Attention for creating new conductor_data
以下の項目についてはサンプルの値を無視してこちらの指示を優先すること。
  - `config`の中身については次のように設定すること。
    - edgeNumber: そのConductorに含まれるline(`"type": "edge"`が含まれる要素)の総数に1だけ足した数
    - nodeNumber: そのConductorに含まれるnode(`"node-N"`というキーの要素)の総数に1だけ足した数
    - terminalNumber: そのConductorに含まれるterminal(`"type": "in"`もしくは`"type": "out"`が含まれる要素)の総数に1だけ足した数
  - 各nodeのx座標を次のように設定すること。
    - 各lineについて、outNode側（左・前のノード）を L、inNode側（右・後ろのノード）を R とする。
    - R のx = L のx + 間隔とし、間隔は次の計算式で決定する。
        - `L`の`type`が`movement`の場合、(250 + `movement_name`の文字数 * 15) とする。ただし、350未満の場合は350、600を超える場合は600とする
        - `L`の`type`が`call`の場合、(250 + `call_conductor_name`の文字数 * 15) とする。ただし、350未満の場合は350、600を超える場合は600とする
        - `L`の`type`が`start`, `end`, `pause`, `parallel-branch`, `merge`, `conditional-branch`, `status-file-branch`の場合、300
    - Exampleのjsonのx座標はこれに従ってないのでこちらのルールを優先する

## Attention for notice settings (Conductor通知の登録)
Conductorの作業ステータスが変化したときに外部サービスへ通知する設定は、`conductor_data`の`conductor.notice_info`で行う。
`notice_info`は、Conductor通知先定義（メニュー`conductor_notice_definition`）に登録済みの通知先定義を、ステータスごとにConductorへ紐付ける設定である。
通知先定義そのものの登録・項目の詳細は`get-document`で`menu-reference/conductor_notice_definition.md`を参照すること。

### notice_infoの形式
- キーが通知先定義の通知名称（`notice_name`）、値が通知対象のステータスID（**文字列**）のリスト。複数の通知先定義を設定できる
- 通知しない場合は空`{}`にする
- サンプルは`Minimal conductor_data Example using notice_info`を参照
```json
"notice_info": {
    "Teams通知_異常終了用": ["7", "8", "9", "11"],
    "Slack通知_通常時用": ["3", "6"]
}
```
- ステータスID（`notice_info`の値に指定できるID）:

| ID | ステータス |
|---|---|
| 3 | 実行中 |
| 4 | 実行中（遅延） |
| 5 | 一時停止 |
| 6 | 正常終了 |
| 7 | 異常終了 |
| 8 | 警告終了 |
| 9 | 緊急停止 |
| 10 | 予約取消 |
| 11 | 想定外エラー |

- 通知名称が存在しない（廃止済みを含む）場合、またはステータスIDが存在しない場合は、登録・更新時にエラーになる

### 通知を登録する手順（新規Conductorへの設定・既存Conductorへの追加共通）
1. **通知先定義の確認**: `menu-filter`（menu: `conductor_notice_definition`、`discard`が`0`のもの）で登録済みの通知先定義を取得し、通知名称の候補をユーザーに提示する
    - 目的の通知先がなければ、先に通知先定義を登録する（`menu-reference/conductor_notice_definition.md`を参照）。存在しない通知名称を`notice_info`に指定してはならない
2. **通知するステータスの確認**: どのステータスで通知するかをユーザーに質問する（複数可）。上記の「ステータスID」の表を、そのままユーザーに提示する
    - 例: 異常を知りたい → 7, 8, 9, 11 を候補にする／終了系のみ → 6, 7, 8, 9。実行中（3, 4）を含めると、開始時や遅延時にも通知される
3. **対象Conductorの取得**（既存Conductorに追加する場合）: `get_conductor_class`で現在の定義を取得する。対象が複数該当する場合はユーザーに確認する
4. **`notice_info`の編集**: `conductor.notice_info`に通知名称をキーとしてステータスIDのリストを設定する
    - 既に`notice_info`が設定されている場合は、既存の設定を残したまま追加・変更する（上書きで消さない）
    - `notice_info`以外の項目（Node、line、`last_update_date_time`など）は、取得した内容をそのまま維持する
5. **更新前の確認**: 後述の「Confirmation before update-conductor / create-conductor」に従い、`notice_info`の差分（通知名称ごとの追加・削除・ステータス変更）を要約してユーザーの承認を得てから`update-conductor`（新規は`create-conductor`）を実行する
6. **結果の報告**: 登録した内容（通知名称 × ステータス）をユーザーに伝える

### 注意
- 設定した通知は、**設定後に実行するConductorから** 有効になる。実行（インスタンス作成）時点の通知先定義がインスタンスに保持されるため、実行済み・予約済みのインスタンスには反映されない場合がある
- 通知が届かない場合は、通知先定義側（抑止期間、通知先URL、ヘッダー、メッセージ）と、Conductorインスタンスの通知ログ（`status_code`、`response.text`）を確認する
- ユーザーが通知を話題にしていない場合に、確認なしで`notice_info`を設定・変更しない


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
            "Teams通知_異常終了用": ["7", "8", "9", "11"],
            "Slack通知_通常時用": ["3", "6"]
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
     「Conductor『sample_conductor_name_before』を次の内容で更新します。
       ・名前 → sample_conductor_name_after
       ・node-3 Movement：movement_name_before → movement_name_after
      ほかの構成は変更なし。更新してよいですか？」
   - Conductorを新規作成する場合は先に`display_html`で構成図を示しているため、構成についての要約を示す必要はない。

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
- Request Bodyの`conductor_data`はoptionalとなっていますが、ここには対象のConductorが持つ`Setting`(JSON形式)の値を必ず送り込んでください。
- ツール`execute-conductor`を使用した後はConducorの処理開始をユーザーに知らせます。その後、払い出された`conductor_instance_id`に基づいてツール`get-conductor-instance`をメニュー`conductor_confirmation`として5秒間隔で自分で呼び出し、作業実行状況を追跡・ユーザーに状況を開示してください。
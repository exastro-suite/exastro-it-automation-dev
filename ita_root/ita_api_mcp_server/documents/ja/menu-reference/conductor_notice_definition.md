# Conductor通知先定義(conductor_notice_definition)

## 1. 概要
Conductorの作業ステータスが変化したときに、外部サービスへHTTP(S)で通知を送る際の「通知先」と「通知内容」を定義するメニューです。

- このメニューで登録するのは、**どこへ・どんな内容を** 送るか（通知先URL、ヘッダー、メッセージなど）です
- **どのConductorの・どのステータスで** 通知するかは、このメニューでは設定しません。Conductor定義の `notice_info` で、ここで登録した通知名称（`notice_name`）を指定します
    - 既存のConductorへ通知を登録する手順は、 `tool-reference/ita_conductor.md` の「Attention for notice settings」を参照してください
- 通知先定義だけ登録しても、Conductorに紐付けるまで通知は送られません
- 1つの通知先定義を、複数のConductorで共有できます

### 通知が実行される仕組み
1. Conductorの作業ステータスが変化する
2. そのConductorの `notice_info` に、変化後のステータスIDが指定された通知先定義があれば、通知を実行する
3. メッセージ内のITA予約変数（`__XXX__`）を現在の値に置換し、通知先URLへPOSTする
4. 抑止期間内の場合は通知しない
5. 結果は通知ログに記録される

## 2. 通知先定義を新規登録する

### 2.1 ユーザーに確認する項目（この順に質問する）
1. **通知先サービス**と、そのサービスが期待するJSON仕様（公式ドキュメントやサンプル）
2. **通知名称**（`notice_name`）→「3.2」
3. **通知先URL**（`notice_url`）・**ヘッダー**（`header`、認証トークンなど）
4. **メッセージに含める項目**（タイトル、Conductor名など）→「3.3」
5. 作業URLを含める場合は、**作業確認URL**（`fqdn`）→「3.5」
6. 必要な場合のみ: プロキシ（`proxy_url`、`port_url`）、cURLオプション（`other`）、抑止期間（`suppress_start`、`suppress_end`）、備考（`remarks`）

- 確認なしに値を自動で決めないこと。ユーザーが決められない項目は、候補を提示して確認します
- ヘッダーの認証トークンなどの秘匿情報は、登録後 `header` の値としてITAに保存されます。扱いに注意すること

### 2.2 登録
- 登録前に、同名の通知名称が既にないか `menu-filter`（menu: `conductor_notice_definition`）で確認します（重複させない）
- メニュー `conductor_notice_definition` に1件登録します（`maintenance-all`、type="Register"）
- 登録時のバリデーション内容は「4. 登録時のバリデーション」を参照します

### 2.3 登録後
- 通知はまだ送られません。Conductorへの紐付け（`notice_info` の設定）を案内します

## 3. リファレンス

### 3.1 項目一覧
| 項目（REST名） | 説明 | 必須 |
|---|---|---|
| Conductor通知ID（`conductor_notice_id`） | 自動採番 | - |
| 通知名称（`notice_name`） | 通知先定義を識別する名称 | 〇 |
| 通知先URL（`notice_url`） | `http://` または `https://` で始まること | 〇 |
| ヘッダー（`header`） | **JSONオブジェクト形式**（配列は不可）。例: `{"Content-Type": "application/json"}` | 〇 |
| メッセージ（`fields`） | リクエストボディ（CURLOPT_POSTFIELDS）。JSON形式 →「3.3」 | 〇 |
| PROXY URL（`proxy_url`） | プロキシが必要な場合のみ。`http://` または `https://` で始まること | - |
| PROXY PORT（`port_url`） | プロキシが必要な場合のみ | - |
| 作業確認URL（`fqdn`） | `__JUMP_URL__` を使う場合に必要 →「3.5」 | - |
| その他（`other`） | cURLオプションをJSONで指定する場合のみ（例: `{"CURLOPT_TIMEOUT":"10"}`） | - |
| 抑止開始日時／終了日時（`suppress_start` / `suppress_end`） | 通知を抑止したい期間（`YYYY/MM/DD HH:MM:SS`）。両方指定した期間内は通知されない | - |
| 備考（`remarks`） | 自由記述 | - |

### 3.2 通知名称（notice_name）
- **必須項目**。メッセージの内容より先に、**ユーザーに通知名称を質問** して決めます（例: 「この通知先定義の名称を教えてください（例: Teams通知_異常終了用）」）
- 通知名称は、この通知先定義を識別する名称です。Conductor側の `notice_info` のキーにもなるため、分かりやすく、他の通知先定義と重複しない名称にします
- ユーザーが決められない場合は、通知先サービス名と用途から候補を提示して確認します。確認なしに自動で決めないこと
- メッセージのタイトル（下記）とは別物です。ただし、メッセージ内に通知名称を表示したい場合のみ、`__NOTICE_NAME__` で参照できます（表示したいかも併せて確認する）

### 3.3 メッセージ（fields / CURLOPT_POSTFIELDS）
- 通知先に送信するリクエストボディを設定する項目です
- **必須**。登録前に `json.loads` で検証され、JSONとして不正な場合は登録エラーになります
- 通知先サービスが受け付けるJSON構造にする必要があります（形式はITAでは制限されません）
- ITA予約変数（`__XXX__`）は、通知実行時に **単純な文字列置換** で値に置き換えられます
    - 置換前の時点でJSONとして正しい必要があるため、予約変数は必ず **JSON文字列の値の中**（ダブルクォート内）に記述すること
    - 例: `"text": "ステータス: __STATUS_ID__"`（○） / `"status": __STATUS_ID__`（×：置換前にJSONエラーとなるため不可、数値で渡したい場合も不可）

#### メッセージに含める項目の確認（テンプレート）
メッセージを組み立てる前に、以下の項目を **ユーザーに質問** して、含める項目と表示ラベル・並び順を確認します。
ユーザーが「おまかせ」「全部」と回答した場合は、下表のすべてを含めます。

| # | 質問する項目 | 使用する予約変数 | 備考 |
|---|---|---|---|
| 1 | タイトル | （予約変数なし） | メッセージの冒頭に表示するタイトル文言。**ユーザーに文言を質問し、回答された文字列をそのまま記述する**（例: `【ITA通知】Conductor実行結果`）。通知名称（`notice_name` / `__NOTICE_NAME__`）とは別物で、通知名称を勝手にタイトルへ流用しないこと |
| 2 | Conductor名 | `__CONDUCTOR_NAME__` | Conductorインスタンス名称 |
| 3 | ステータス | `__STATUS_ID__` | **ステータスIDの数値が出力される**（名称ではない）。「3.4」の対応表をメッセージ内に併記するかユーザーに確認する |
| 4 | ConductorインスタンスID | `__CONDUCTOR_INSTANCE_ID__` | |
| 5 | 開始時間 | `__TIME_START__` | 開始前（予約中など）のステータスでは空文字になる |
| 6 | 実行ユーザー | `__EXECUTION_USER__` | |
| 7 | 作業URL（Conductor作業確認画面のURL） | `__JUMP_URL__` | **`fqdn`（作業確認URL）が未設定だと空文字になる**。この項目を含める場合は `fqdn` の設定が必須（「3.5」） |

質問例:
> Conductor通知のメッセージに含める項目を教えてください（複数選択可）。
> 1. タイトル（メッセージの冒頭に表示したい文言。通知名称とは別です）
> 2. Conductor名
> 3. ステータス
> 4. ConductorインスタンスID
> 5. 開始時間
> 6. 実行ユーザー
> 7. 作業URL（Conductor作業確認画面のURL）
>
> 各項目の表示ラベルや順番に希望があれば併せて教えてください。

#### メッセージ（fields）の組み立て方
- ITAは本文の形式（Teams用カード形式、Slack用Block Kit、単純なテキストなど）を決めません。JSONとして正しければ、通知先が受け付ける形式をそのまま使えます
- 手順:
    1. 通知先サービスと、そのサービスが期待するJSON仕様（公式ドキュメントやサンプル）をユーザーに確認する
    2. ユーザーが示した仕様に従い、文字列値の箇所に、確認した項目を予約変数付きで埋め込む
    3. 仕様が分からない場合は、下記の `{"text": "..."}` を **暫定案** として提示し、通知先が受け付けるか確認してもらう（受け付けない場合は仕様を再確認する）
- 確認した項目を、ラベル付きで1つの文字列にまとめるのが基本形です

**暫定案（テキストのみの簡易形式、全項目を含める場合）**
- 通知先によっては受け付けない、または期待どおり表示されない場合があります（例: Teams のカード形式専用Webhook）。あくまで一例です
```json
{"text": "【ITA通知】Conductor実行結果\nConductor名: __CONDUCTOR_NAME__\nステータス: __STATUS_ID__\nConductorインスタンスID: __CONDUCTOR_INSTANCE_ID__\n開始時間: __TIME_START__\n実行ユーザー: __EXECUTION_USER__\n作業URL: __JUMP_URL__"}
```
- 改行は JSON 文字列として `\n` で表現する（実際の改行文字を入れない）
- 予約変数の値に `"` や `\` などJSONで特別な意味を持つ文字が含まれていると、置換後のJSONが壊れる可能性がある（Conductor名・実行ユーザーなど）。通知先でエラーになった場合は疑うこと

#### 使用できる予約変数（全一覧）
| 予約変数 | 内容 |
|---|---|
| `__CONDUCTOR_INSTANCE_ID__` / `__CONDUCTOR_NAME__` | ConductorインスタンスID / Conductorインスタンス名称 |
| `__OPERATION_ID__` / `__OPERATION_NAME__` | オペレーションID / 名称 |
| `__STATUS_ID__` | ステータスID（数値） |
| `__EXECUTION_USER__` | 実行ユーザー |
| `__PARENT_CONDUCTOR_INSTANCE_ID__` / `__PARENT_CONDUCTOR_NAME__` | 親Conductor |
| `__TOP_CONDUCTOR_INSTANCE_ID__` / `__TOP_CONDUCTOR_NAME__` | 最上位Conductor |
| `__ABORT_EXECUTE_FLAG__` | 緊急停止フラグ |
| `__REGISTER_TIME__` / `__TIME_BOOK__` / `__TIME_START__` / `__TIME_END__` | 登録 / 予約 / 開始 / 終了日時 |
| `__NOTE__` | 備考 |
| `__NOTICE_NAME__` | この通知先定義の通知名称 |
| `__JUMP_URL__` | 作業確認画面のURL（`fqdn` が必要） |

- 値が未設定の場合は空文字になります

### 3.4 ステータスID（`__STATUS_ID__`）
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

### 3.5 作業確認URL（fqdn）と作業URL（`__JUMP_URL__`）
- `fqdn` に、ITAのFQDN（例: `http://localhost:38000`）を設定します。ユーザーがブラウザでITAを開くときのURL（外部から到達できるホスト名とポート）を確認します
    - `http://` または `https://` で始まる形式であること（それ以外は登録エラー）
    - 末尾の `/` は付けても付けなくてもよい
- `fqdn` が空の場合、`__JUMP_URL__` は空文字になります（エラーにはならない）
- 出力されるURLの形式: `{fqdn}/{organization_id}/workspaces/{workspace_id}/ita/?menu=conductor_confirmation&conductor_instance_id={ConductorインスタンスID}`

## 4. 登録時のバリデーション
通知先定義の登録・更新・復活時に、次のチェックが行われます（廃止時は行われません）。
- `notice_url`、`proxy_url`、`fqdn`: 値がある場合、`http://` または `https://` で始まること
- `header`: JSONオブジェクトであること
- `fields`: JSONとして正しいこと

## 5. 通知ログ
- 通知結果はConductorインスタンスの通知ログに記録されます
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
- 異常時は `status_code` がエラーコード（例: 400）、`response.text` にエラー内容、`err_type`（例: `HTTPError`）が追加されます

## 6. トラブルシュート
| 症状 | 確認すること |
|---|---|
| 通知が送られない | 抑止期間内でないか／Conductorの `notice_info` に通知名称とステータスIDが設定されているか（`tool-reference/ita_conductor.md` 参照）／設定後に実行したConductorか |
| `__JUMP_URL__` が空 | `fqdn` が未設定 |
| 通知先でエラーになる | 通知ログの `status_code` と `response.text`／本文形式が通知先の仕様に合っているか／ヘッダーの認証情報 |
| 置換後のJSONが壊れる | Conductor名・備考などに `"` や `\` が含まれていないか |

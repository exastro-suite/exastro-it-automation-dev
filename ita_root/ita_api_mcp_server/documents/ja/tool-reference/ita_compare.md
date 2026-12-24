# compare tool reference

## how to use compare-execute
- パラメータ
    - `menu` は通常 `compare_execute`です。
    - `compare` は比較設定の名前（ `compare_name` ）です。
    - `base_date_1` と `base_date_2` は `YYYY/MM/DD hh:mm:ss` 形式です。
    - `host` はホスト名のリストで、省略すると全ホストが対象です。
- 基準日時の意味と省略方法
    - 基準日時は、対象オペレーションの「最終実行日時」です。未実行なら「実行予定日時」になります。
    - 画面では空欄にすると最新が使われます。
    - ただしツールのスキーマでは `base_date_1/2` が必須です。「最新」を指定するときに何を渡すか（例：現在日時）を明記してください。
- 結果の構造
    - 結果は、対象ホスト一覧（差分の有無）と、ホストごとの項目別の明細です。
    - 明細は、項目名・差分有無・パラメータシート1/2の値・備考で構成されます。
- 比較実行結果におけるファイル項目について
    - その項目がファイルアップロード項目である場合、`_file_compare_execute_flg.<item>` の値は `true` です。
    - `_file_compare_execute_info.<item>` には次が含まれます:
        - `file_data_diff_flg` : ファイル内容に差分あり
        - `file_name_diff_flg` : ファイル名が異なっている
        - `file_mimetype` : {item: {target_data_1: {name: mimetype}, target_data_2: {name: mimetype}}}
        - `parameter` : `compare-files` に渡す引数
          (compare / base_date_1 / base_date_2 / host / copmare_target_column)
          キーは `copmare_*` のように表記される
        - `file_target` : 各シートのファイルの取得先（ `target_data_1` / `target_data_2` ごとの `menu_name_rest` / `uuid` / `column_name_rest` / `file_name` ）。`show_compare` が、ファイルのダウンロード・プレビューに使う（そのまま渡すこと）
    - 仮に `file_name_diff_flg` が `false` かつ `_data_diff_flg` が `false` の場合でも、ファイル項目の内容に差分がある可能性があります。ファイル差分を確認する価値があるかどうかを `file_data_diff_flg` で判断してください。
- 結果に含まれない情報
    - レコード番号、ホスト名、オペレーション名、基準日時は結果に出ません。
    - AIは、比較対象のシート名、基準日時、ホストを自分で補って表示します。
- バンドル形式のシート
    - 項目名は `項目名[代入順序]` の形式で表示されます。
- ファイルアップロード項目
    - テキストファイルは差分の内容を見られますが、バイナリは見られません。
- プルダウン・パラメータシート参照項目
    - 参照先が廃止済みの場合は「ID変換失敗(X)」と表示されます。
- 表示方法
    - 結果は `show_compare`(表示ツール) で表示します。 `compare-execute`の結果データ（ `result.data` ）をそのまま、比較名称と基準日時1、2と共に渡してください。
    - 結果データの表示に `display_html` を使用しないでください。
    - パラメータの差分とファイル差分は `show_compare`(表示ツール) で表示します。同じ内容をMarkdownでも重ねて出力しないでください。
    - 比較結果の表示結果はAIに返りません。比較結果の表示後には差分の要約を追記してください。
    - 差分があるホストと項目を強調し、同じ内容を Markdown でも重ねて出力しないでください。

## how to use compare-files
- パラメータ
    - `menu` は通常 `compare_execute`です。
    - `compare` 、 `base_date_1` 、 `base_date_2` に入る値は `compare-execute` ツールと同じものです。
    - `host` は単独のホスト名です。複数のホストに対応する場合はホストごとにこのツールを呼び出してください。
    - `compare_target_column` は入力順序を添えた項目名です(e.g. `ファイル[1]`)。`_file_compare_execute_info.<item>.parameter.copmare_target_column` の値を使用してください。
- 結果の構造（result.data）
    - `config.target_compare_file_info` : 基準日時1、2及びオペレーション1、2及び対象ホスト
    - `unified_diff.diff_result` : ユニファイド形式の差分テキスト
        - `---` / `+++` / `@@` / `-` / `+` / space (変更なし) の符号で行を開始
        - `---` と `+++` に挟まれたファイル名同士は同一の可能性あり
        - 差分は加筆のみ、または削除のみの可能性あり
    - `unified_diff.file_data.menu_1/menu_2` : `name` （ファイル名）と `data` (特定のケースでは空文字)
    - 結果データには項目名が含まれていません。
- 注釈
    - テキストファイルのみ比較可能です（ `file_mimetype` を確かめてください）。
    - 読み取り専用のツールです。副作用はありません。

## compare-files の戻り値
- `result.data.unified_diff.diff_result`: unified diff 文字列（---/+++/@@/-/+）
- `result.data.unified_diff.file_data.menu_1/menu_2.name`: ファイル名（data は空の場合がある）
- `result.data.config.target_compare_file_info`: 基準日時・オペレーション名・ホスト名
- 戻り値に比較対象の項目名は含まれないため、呼び出し元で保持すること

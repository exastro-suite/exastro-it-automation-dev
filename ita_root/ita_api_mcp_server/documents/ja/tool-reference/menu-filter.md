# menu-filter tool reference

## file parameter
- 最初に「いいえ」と指定してください。
- ファイルが必須であるためオプションを「はい」に設定する場合は、オプションを「いいえ」に設定したときに取得したリストに基づいてレコード数を十分に絞り込む`filter_conditions`を指定する必要があります。

## Paging (page / per_page)
レコード数が多いメニューを全件取得すると、応答が大きくなりすぎる場合があります。その場合は、`page` と `per_page` を指定してページ単位で取得してください。

- 推奨手順: 先に `menu-filter-count` で件数を確認し、件数が多い場合は `page` / `per_page` を指定して取得します。
- `page`: ページ番号です(1始まり、最大 1000000)。`per_page`: 1ページあたりの件数です(既定値 100、最大 1000)。
- `page` と `per_page` の両方を省略した場合は、従来どおり該当レコードを全件返します。
- 指定した場合、`data` は指定したページのレコードのリストのままで、結果のトップレベルに `pager`(ページ情報)が付きます。
  - `pager.page` / `pager.per_page`: 返したページ番号と1ページあたりの件数
  - `pager.total_count` / `pager.total_pages`: このツールでは数えないため、常に `null` です。全件数が必要な場合は `menu-filter-count` を使用してください。
- `page` を1ずつ増やして取得し、`data` の件数が `per_page` 未満になるか、`data` が空になった時点で終了します(最後のページがちょうど `per_page` 件の場合は、次のページが空で返ります)。
- 並び順は主キー順で固定されます。取得の途中でレコードの登録・廃止が行われない限り、ページ間でレコードが重複・欠落することはありません。取得の途中でデータが変更された場合は、ページ間でレコードが重複・欠落することがあります。
- `file` を「はい」にする場合も、ページ内のレコード数で判定されます。

```json
// Get the 2nd page, 50 records per page
{"menu": "operation_list", "page": 2, "per_page": 50}
```

## Filter Conditions Format
このセクションでは、`.filter_conditions` のパラメータを指定する方法について説明します

### Supported Search Options
- **NORMAL**: 部分一致 - `{"column_name_rest": {"NORMAL": "exact_value"}}`
- **LIST**: 複数の値 (完全一致) - `{"column_name_rest": {"LIST": ["value1", "value2"]}}`
- **RANGE**: 範囲検索 - `{"column_name_rest": {"RANGE": {"START": "min", "END": "max"}}}`

### Examples
```json
// Exact match
{"operation_name": {"NORMAL": "operation name"}}

// Multiple values
{"status": {"LIST": ["Completed", "Executing"]}}

// Empty = get all records
{}
```

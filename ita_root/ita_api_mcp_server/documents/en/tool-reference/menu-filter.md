# menu-filter tool reference

## file parameter
- Specify "No" first.
- If you need to set the option to "Yes" because the file is required, you must specify `filter_conditions` that sufficiently narrow down the number of records, based on the list obtained when the option was set to "No".

## Paging (page / per_page)
Fetching all records of a menu that has many records can make the response too large. In that case, specify `page` and `per_page` to fetch the records page by page.

- Recommended procedure: first check the number of records with `menu-filter-count`, and if there are many, fetch them with `page` / `per_page`.
- `page`: page number (starting from 1, maximum 1000000). `per_page`: number of records per page (default 100, maximum 1000).
- If both `page` and `per_page` are omitted, all matching records are returned as before.
- When specified, `data` is still the list of records of the specified page, and a top-level `pager` (paging info) is added to the result.
  - `pager.page` / `pager.per_page`: the returned page number and records per page
  - `pager.total_count` / `pager.total_pages`: not counted by this tool, so they are always `null`. Use `menu-filter-count` when you need the total number of records.
- Increase `page` by one, and stop when the number of records in `data` is less than `per_page`, or when `data` is empty (when the last page has exactly `per_page` records, the next page is returned empty).
- The order is fixed by primary key. Unless records are registered or discarded while you are fetching, records are neither duplicated nor missed between pages. If data changes in the middle of fetching, records may be duplicated or missed between pages.
- When `file` is set to "Yes", the record limit check is applied to the number of records in the page.

```json
// Get the 2nd page, 50 records per page
{"menu": "operation_list", "page": 2, "per_page": 50}
```

## Filter Conditions Format
This section describes how to specify the `.filter_conditions` parameter.

### Supported Search Options
- **NORMAL**: Partial match - `{"column_name_rest": {"NORMAL": "exact_value"}}`
- **LIST**: Multiple values (exact match) - `{"column_name_rest": {"LIST": ["value1", "value2"]}}`
- **RANGE**: Range search - `{"column_name_rest": {"RANGE": {"START": "min", "END": "max"}}}`

### Examples
```json
// Exact match
{"operation_name": {"NORMAL": "operation name"}}

// Multiple values
{"status": {"LIST": ["Completed", "Executing"]}}

// Empty = get all records
{}
```

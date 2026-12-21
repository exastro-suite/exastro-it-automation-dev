# compare tool reference

## how to use compare-execute
- Parameters
    - `menu` is usually `compare-execute`.
    - `compare` is the name of the comparison configuration (`compare_name`).
    - `base_date_1` and `base_date_2` are in `YYYY/MM/DD hh:mm:ss` format.
    - `host` is a list of host names; if omitted, all hosts are targeted.
- Meaning of base dates and how to omit them
    - The base date is the "last execution date/time" of the target operation. If not executed, it becomes the "scheduled execution date/time".
    - On the screen, if left blank, the latest is used.
    - However, in the tool schema, `base_date_1/2` are required. Please specify what to pass when specifying "latest" (e.g., current date/time).
- Result structure
    - The result includes a list of target hosts (with/without differences) and item-by-item details for each host.
    - Details consist of item name, presence of differences, values from parameter sheet 1/2, and remarks.
- About file items in comparison execution results
    - If the item is a file upload item, `_file_compare_execute_flg.<item>` becomes `true`.
    - `_file_compare_execute_info.<item>` includes the following:
        - `file_data_diff_flg`: File content has differences
        - `file_name_diff_flg`: File names are different
        - `file_mimetype`: {item: {target_data_1: {name: mimetype}, target_data_2: {name: mimetype}}}
        - `parameter`: Arguments to pass to `compare-files`
          (compare / base_date_1 / base_date_2 / host / copmare_target_column)
          Keys are expressed as `copmare_*`
    - Even if `file_name_diff_flg` is `false` and `_data_diff_flg` is `false`, there may still be differences in the file item content. Use `file_data_diff_flg` to determine whether it's worth checking file differences.
- Information not included in results
    - Record number, host name, operation name, and base date/time are not included in the results.
    - The AI supplements and displays the comparison target sheet name, base date/time, and host.
- Bundle format sheets
    - Item names are displayed in the format `item_name[substitution_order]`.
- File upload items
    - Text files can show difference content, but binary files cannot.
- Pull-down and parameter sheet reference items
    - If the reference target is abolished, it's displayed as "ID conversion failed (X)".
- Display method
    - Results are displayed with `display tool`. Pass the result data from `compare-execute` (`result.data`) as-is, along with the comparison name and base dates 1 and 2.
    - Do not use `display_html` to display result data.
    - Parameter differences and file differences are displayed with `display tool`. Do not duplicate the same content in Markdown output.
    - Comparison result display results are not returned to the AI. After displaying comparison results, append a summary of differences.
    - Emphasize hosts and items with differences, and do not duplicate the same content in Markdown output.

## how to use compare-files
- Parameters
    - `menu` is usually `compare-execute`.
    - The values for `compare`, `base_date_1`, and `base_date_2` are the same as the `compare-execute` tool.
    - `host` is a single host name. For multiple hosts, call this tool for each host.
    - `compare_target_column` is the item name with input order appended (e.g., `ファイル[1]`). Use the value from `_file_compare_execute_info.<item>.parameter.copmare_target_column`.
- Result structure (result.data)
    - `config.target_compare_file_info`: Base dates 1 and 2, operations 1 and 2, and target host
    - `unified_diff.diff_result`: Unified format difference text
        - Lines start with `---` / `+++` / `@@` / `-` / `+` / space (no change) symbols
        - File names enclosed between `---` and `+++` may be the same
        - Differences may be additions only, or deletions only
    - `unified_diff.file_data.menu_1/menu_2`: `name` (file name) and `data` (empty string in certain cases)
    - Item names are not included in the result data.
- Notes
    - Only text files can be compared (check `file_mimetype`).
    - This is a read-only tool. There are no side effects.

## compare-files return values
- `result.data.unified_diff.diff_result`: unified diff string (---/+++/@@/-/+)
- `result.data.unified_diff.file_data.menu_1/menu_2.name`: file name (data may be empty)
- `result.data.config.target_compare_file_info`: base date/time, operation name, host name
- The return value does not include the comparison target item name, so it should be retained by the caller

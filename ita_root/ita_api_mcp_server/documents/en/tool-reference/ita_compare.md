# compare tool reference

## how to use compare-execute
- Parameters
    - `menu` is typically `compare_execute`.
    - `compare` is the name of the comparison configuration (`compare_name`).
    - `base_date_1` and `base_date_2` are in `YYYY/MM/DD hh:mm:ss` format.
    - `host` is a list of hostnames; if omitted, all hosts are targeted.
- Meaning of base date/time and how to omit
    - The base date/time refers to the "last execution date/time" of the target operation. If not executed yet, it becomes the "scheduled execution date/time".
    - In the UI, leaving it blank uses the latest date/time.
    - However, in the tool schema, `base_date_1/2` are required. Please specify what to pass when indicating "latest" (e.g., current date/time).
- Result structure
    - The result includes a list of target hosts (with/without differences) and detailed breakdowns by item for each host.
    - Details consist of item name, presence of differences, values from parameter sheets 1/2, and remarks.
- Regarding file items in comparison execution results
    - If the item is a file upload item, `_file_compare_execute_flg.<item>` becomes `true`.
    - `_file_compare_execute_info.<item>` includes the following:
        - `file_data_diff_flg`: There are differences in file contents
        - `file_name_diff_flg`: File names are different
        - `file_mimetype`: {item: {target_data_1: {name: mimetype}, target_data_2: {name: mimetype}}}
        - `parameter`: Arguments to pass to `compare-files`
          (compare / base_date_1 / base_date_2 / host / copmare_target_column)
          Keys are expressed as `copmare_*`
        - `file_target`: Where to get the files of each sheet (`menu_name_rest` / `uuid` / `column_name_rest` / `file_name` for each of `target_data_1` / `target_data_2`). `show_compare` uses it for downloading and previewing files (pass it through as-is)
    - Even if `file_name_diff_flg` is `false` and `_data_diff_flg` is `false`, there may still be differences in the file item content. Use `file_data_diff_flg` to determine whether it's worth checking file differences.
- Information not included in results
    - Record number, hostname, operation name, and base date/time are not included in the results.
    - The AI supplements and displays the comparison target sheet name, base date/time, and host.
- Bundle format sheets
    - Item names are displayed in the format `item_name[substitution_order]`.
- File upload items
    - Text files can show difference contents, but binary files cannot.
- Pull-down and parameter sheet reference items
    - If the reference target is deprecated, it displays as "ID conversion failed (X)".
- Display method
    - Results are displayed with `show_compare` (the display tool). Pass the result data from `compare-execute` (`result.data`) directly along with the comparison name and base dates 1 and 2.
    - Do not use `display_html` to display result data.
    - Parameter differences and file differences are displayed with `show_compare` (the display tool). Do not duplicate the same content in Markdown output.
    - Comparison results are not returned to the AI. After displaying comparison results, add a summary of the differences.
    - Emphasize hosts and items with differences, and do not duplicate the same content in Markdown output.

## how to use compare-files
- Parameters
    - `menu` is typically `compare_execute`.
    - The values for `compare`, `base_date_1`, and `base_date_2` are the same as those for the `compare-execute` tool.
    - `host` is a single hostname. To handle multiple hosts, call this tool for each host.
    - `compare_target_column` is the item name with input order (e.g., `File[1]`). Use the value from `_file_compare_execute_info.<item>.parameter.copmare_target_column`.
- Result structure (result.data)
    - `config.target_compare_file_info`: Base dates 1 and 2, operations 1 and 2, and target host
    - `unified_diff.diff_result`: Unified format diff text
        - Lines start with `---` / `+++` / `@@` / `-` / `+` / space (no change) indicators
        - Filenames enclosed by `---` and `+++` may be identical
        - Differences may be additions only or deletions only
    - `unified_diff.file_data.menu_1/menu_2`: `name` (filename) and `data` (empty string in certain cases)
    - Item names are not included in the result data.
- Notes
    - Only text files can be compared (check `file_mimetype`).
    - This is a read-only tool with no side effects.

## compare-files return values
- `result.data.unified_diff.diff_result`: unified diff string (---/+++/@@/-/+)
- `result.data.unified_diff.file_data.menu_1/menu_2.name`: Filename (data may be empty)
- `result.data.config.target_compare_file_info`: Base date/time, operation name, hostname
- The comparison target item name is not included in the return value, so it must be retained by the caller

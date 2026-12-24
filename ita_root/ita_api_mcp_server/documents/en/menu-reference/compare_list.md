# compare_list reference
- Each item

| Item | Content |
|---|---|
| `compare_id` | Auto-numbered, so leave it empty during registration. |
| `compare_name` | Must be unique and within 255 bytes. Naming example: (e.g., `verification_env_deploy_config_vs_production_env_deploy_config` ). |
| `target_menu_1` / `target_menu_2` | Since they are IDColumns, specify the **display value of the menu name** obtained with `list-menu-info-pulldown`. |
| `detail_flg` | Either `"True"` or `"False"`. |

- Conditions for comparable sheets
    - Only "parameter sheets (host/operation)" are eligible (determined by `sheet_type` in `menu_definition_list`).
    - Data sheets are not eligible.
    - Combinations of "normal sheet" and "bundle (vertical) sheet" cannot be compared.
- Determination rules for `detail_flg`
    - Execute `list-menu-info` for both sheets and compare item names and item counts.
    - If they match completely, set it to `False`.
    - If they do not match, set it to `True` and proceed to register `compare_detail`.
    - If unable to determine, do not guess and confirm with the user.
- Order of sheet 1 and sheet 2
    - Affects the left-right arrangement of comparison results. Clearly state that in "compare A and B," A is 1 and B is 2.
- Checking existing records
    - Before registration, check with `menu-filter` whether there is an existing configuration for the same sheet combination.
    - Check including deprecated records, as duplicate names may cause registration failures.
    - If an existing configuration exists, prioritize reusing it as the first option.

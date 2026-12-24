#   Copyright 2026 NEC Corporation
#
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS,
#   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#   See the License for the specific language governing permissions and
#   limitations under the License.
#
"""
ITA Compareツール ("compare-execute", "compare-files")

ITAの比較実行を行うツール。

  - compare-execute : menu(メニュー名)・compare(比較名)・base_date_1(基準日時1)・
    base_date_2(基準日時2)・host(ホスト名のリスト)を受け取り、比較を実行する。

  - compare-files : menu(メニュー名)・compare(比較名)・base_date_1(基準日時1)・
    base_date_2(基準日時2)・host(ホスト名)・compare_target_column(比較対象カラム)を受け取り、
    ファイル比較を実行する。

呼び出し先のITAのAPI(ita_api_organization)は、受け取った
menu(URLパスパラメータ)そのものに対してメニュー権限をチェックしている。
このAPIに指定可能なmenu_name_restは、比較実行メニューであるため、
@tool デコレーターの required_menu には空リストを指定する
（menuパラメータがあるため基本的には権限不要）。

--------------------------------------------------------------------------
ITA Compare tools ("compare-execute", "compare-files")

Executes ITA comparison operations.

  - compare-execute : accepts menu (menu name), compare (comparison name),
    base_date_1 (base date 1), base_date_2 (base date 2), and host (list of host names),
    and executes a comparison.

  - compare-files : accepts menu (menu name), compare (comparison name),
    base_date_1 (base date 1), base_date_2 (base date 2), host (host name),
    and compare_target_column (comparison target column), and executes a file comparison.

The downstream ITA API (ita_api_organization) checks menu permission against
the `menu` value itself (a URL path parameter). The menu_name_rest that may be
passed as `menu` for this API is the compare execution menu, so the @tool
decorator's required_menu specifies an empty list (no permission required
since menu parameter is present).
"""
import os

import requests
from flask import g

from libs import tool, HTTPException, build_forward_headers, get_downstream_timeout


@tool(
    name="compare-execute",
    description=(
        "Execute an ITA comparison operation. "
        "Provide the menu name (REST name), comparison name, two base dates (YYYY/MM/DD hh:mm:ss format), "
        "and an optional list of host names to execute a comparison. "
        "Before use, refer to `tool-reference/ita_compare.md` using the `get-document` tool."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "menu": {
                "type": "string",
                "description": "Menu name (REST name). Normally 'compare_execute'."
            },
            "compare": {
                "type": "string",
                "description": "Comparison name to execute"
            },
            "base_date_1": {
                "type": "string",
                "description": "Base date 1 (format: YYYY/MM/DD hh:mm:ss)"
            },
            "base_date_2": {
                "type": "string",
                "description": "Base date 2 (format: YYYY/MM/DD hh:mm:ss)"
            },
            "host": {
                "type": "array",
                "description": "List of host names (optional)",
                "items": {
                    "type": "string"
                }
            }
        },
        "required": ["menu", "compare", "base_date_1", "base_date_2"]
    },
    required_menu=[],
    profile=["AgenticAI"]
)
def tool_compare_execute(arguments: dict, payload: dict) -> dict:
    """
    比較実行を行う

    Execute a comparison operation.

    Parameters:
        arguments (dict): ツールの引数
            - menu (str): メニュー名(REST名) / menu name (REST name)
            - compare (str): 比較名 / comparison name
            - base_date_1 (str): 基準日時1 (YYYY/MM/DD hh:mm:ss形式)
              / base date 1 (format: YYYY/MM/DD hh:mm:ss)
            - base_date_2 (str): 基準日時2 (YYYY/MM/DD hh:mm:ss形式)
              / base date 2 (format: YYYY/MM/DD hh:mm:ss)
            - host (list[str], optional): ホスト名のリスト
              / list of host names
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: 比較実行結果
            - result: APIレスポンスの実行結果 / the execution result returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - menu (str): メニュー名 / menu name

    Raises:
        Exception: 必須パラメータが指定されていない場合
            / if required parameters are not specified
        HTTPException: 比較実行に失敗した場合 / if comparison execution fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    menu = arguments.get("menu", "")
    compare = arguments.get("compare", "")
    base_date_1 = arguments.get("base_date_1", "")
    base_date_2 = arguments.get("base_date_2", "")
    host = arguments.get("host", [])

    if not menu:
        raise Exception("menu is required")
    if not compare:
        raise Exception("compare is required")
    if not base_date_1:
        raise Exception("base_date_1 is required")
    if not base_date_2:
        raise Exception("base_date_2 is required")

    g.applogger.info(f"Parameter menu={menu}, compare={compare}, base_date_1={base_date_1}, base_date_2={base_date_2}")

    # リクエストボディの組み立て
    # Build the request body
    request_body = {
        "compare": compare,
        "base_date_1": base_date_1,
        "base_date_2": base_date_2
    }
    if host:
        request_body["host"] = host

    # このツールが呼び出すのは "/ita/menu/{menu}/compare/execute/" という
    # ITA自身のAPI(ita_api_organization)側のエンドポイントであるため、環境変数
    # ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # This tool calls the "/ita/menu/{menu}/compare/execute/"
    # endpoint of ITA's own API (ita_api_organization), so it uses the
    # ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT environment
    # variables
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    url = "http://{}:{}/api/{}/workspaces/{}/ita/menu/{}/compare/execute/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id, menu
    )

    # 転送用ヘッダーを組み立てる(POSTでボディを送るため"Content-Type"も付与する)
    # Build the headers to forward (also adds "Content-Type" since this is a POST with a body)
    headers = build_forward_headers(method="POST")

    # ITAのAPIへ比較実行のPOSTリクエストを送信する
    # Send a POST request to ITA's API to execute the comparison
    req = requests.post(url, json=request_body, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to execute comparison: {} - {}".format(req.status_code, req.text))
        raise HTTPException("compare-execute", req)

    return {
        "result": req.json(),
        "message": "Comparison execution started successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "menu": menu
    }


@tool(
    name="compare-files",
    description=(
        "Execute an ITA file comparison operation. "
        "Provide the menu name (REST name), comparison name, two base dates (YYYY/MM/DD hh:mm:ss format), "
        "an optional host name, and an optional comparison target column to execute a file comparison. "
        "Before use, refer to `tool-reference/ita_compare.md` using the `get-document` tool."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "menu": {
                "type": "string",
                "description": "Menu name (REST name). Normally 'compare_execute'."
            },
            "compare": {
                "type": "string",
                "description": "Comparison name to execute"
            },
            "base_date_1": {
                "type": "string",
                "description": "Base date 1 (format: YYYY/MM/DD hh:mm:ss)"
            },
            "base_date_2": {
                "type": "string",
                "description": "Base date 2 (format: YYYY/MM/DD hh:mm:ss)"
            },
            "host": {
                "type": "string",
                "description": "Host name (optional)"
            },
            "compare_target_column": {
                "type": "string",
                "description": "Target column for comparison (optional)"
            }
        },
        "required": ["menu", "compare", "base_date_1", "base_date_2"]
    },
    required_menu=[],
    profile=["AgenticAI"]
)
def tool_compare_files(arguments: dict, payload: dict) -> dict:
    """
    ファイル比較実行を行う

    Execute a file comparison operation.

    Parameters:
        arguments (dict): ツールの引数
            - menu (str): メニュー名(REST名) / menu name (REST name)
            - compare (str): 比較名 / comparison name
            - base_date_1 (str): 基準日時1 (YYYY/MM/DD hh:mm:ss形式)
              / base date 1 (format: YYYY/MM/DD hh:mm:ss)
            - base_date_2 (str): 基準日時2 (YYYY/MM/DD hh:mm:ss形式)
              / base date 2 (format: YYYY/MM/DD hh:mm:ss)
            - host (str, optional): ホスト名
              / host name
            - compare_target_column (str, optional): 比較対象カラム
              / comparison target column
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: ファイル比較実行結果
            - result: APIレスポンスの実行結果 / the execution result returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - menu (str): メニュー名 / menu name

    Raises:
        Exception: 必須パラメータが指定されていない場合
            / if required parameters are not specified
        HTTPException: ファイル比較実行に失敗した場合 / if file comparison execution fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    menu = arguments.get("menu", "")
    compare = arguments.get("compare", "")
    base_date_1 = arguments.get("base_date_1", "")
    base_date_2 = arguments.get("base_date_2", "")
    host = arguments.get("host", "")
    compare_target_column = arguments.get("compare_target_column", "")

    if not menu:
        raise Exception("menu is required")
    if not compare:
        raise Exception("compare is required")
    if not base_date_1:
        raise Exception("base_date_1 is required")
    if not base_date_2:
        raise Exception("base_date_2 is required")

    g.applogger.info(f"Parameter menu={menu}, compare={compare}, base_date_1={base_date_1}, base_date_2={base_date_2}, host={host}, compare_target_column={compare_target_column}")

    # リクエストボディの組み立て
    # Build the request body
    request_body = {
        "compare": compare,
        "base_date_1": base_date_1,
        "base_date_2": base_date_2
    }
    if host:
        request_body["host"] = host
    if compare_target_column:
        request_body["copmare_target_column"] = compare_target_column

    # このツールが呼び出すのは "/ita/menu/{menu}/compare/execute/file/" という
    # ITA自身のAPI(ita_api_organization)側のエンドポイントであるため、環境変数
    # ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # This tool calls the "/ita/menu/{menu}/compare/execute/file/"
    # endpoint of ITA's own API (ita_api_organization), so it uses the
    # ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT environment
    # variables
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    url = "http://{}:{}/api/{}/workspaces/{}/ita/menu/{}/compare/execute/file/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id, menu
    )

    # 転送用ヘッダーを組み立てる(POSTでボディを送るため"Content-Type"も付与する)
    # Build the headers to forward (also adds "Content-Type" since this is a POST with a body)
    headers = build_forward_headers(method="POST")

    # ITAのAPIへファイル比較実行のPOSTリクエストを送信する
    # Send a POST request to ITA's API to execute the file comparison
    req = requests.post(url, json=request_body, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to execute file comparison: {} - {}".format(req.status_code, req.text))
        raise HTTPException("compare-files", req)

    return {
        "result": req.json(),
        "message": "File comparison execution started successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "menu": menu
    }

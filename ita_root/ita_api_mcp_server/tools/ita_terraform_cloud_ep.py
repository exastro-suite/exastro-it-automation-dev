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
ITA Terraform Cloud/EP ツール ("create-terraform-organization" / "update-terraform-organization" / "delete-terraform-organization" / "check-terraform-organization" / "create-terraform-workspace" / "update-terraform-workspace" / "delete-terraform-workspace" / "check-terraform-workspace")

連携しているTerraform Cloud/EnterpriseにOrganizationを作成するツール。
  - create-terraform-organization : tf_organization_name(Organization名)と
    email_address(メールアドレス)を受け取り、Terraform Cloud/Enterprise上に
    Organizationを作成する。

  - update-terraform-organization : tf_organization_name(更新対象のOrganization名)と
    email_address(メールアドレス)を受け取り、Terraform Cloud/Enterprise上に
    登録されているOrganizationを更新する。

  - delete-terraform-organization : tf_organization_name(削除対象のOrganization名)を
    受け取り、Terraform Cloud/Enterprise上に登録されているOrganizationを削除する。

実行には、Organization管理メニュー(organization_list_terraform_cloud_ep)、
Workspace管理メニュー(workspace_list_terraform_cloud_ep)に対する権限が必要なため、
それぞれ @tool デコレーターの required_menu に指定している。

ita_api_mcp_serverでは前段の認証プロキシが "User-Id" / "Roles" ヘッダーを
付与する方式を採用しているため、ダウンストリームAPI呼び出し時には、
リクエストで受け取った "User-Id" / "Roles" ヘッダーをそのまま転送する。
呼び出し先のAPIパスは "/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/organization/"
(POST)、および
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/organization/{tf_organization_name}/"
(PATCH / DELETE)、および
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/organization/{tf_organization_name}/check/"
(GET)、および
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/workspace/{tf_organization_name}/"
(POST)、および
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/workspace/{tf_organization_name}/{tf_workspace_name}/"
(PATCH / DELETE)、および
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/organization/{tf_organization_name}/{tf_workspace_name}/check/"
(GET)を使用する。

--------------------------------------------------------------------------
ITA Terraform Cloud/EP tools ("create-terraform-organization" / "update-terraform-organization" / "delete-terraform-organization" / "check-terraform-organization" / "create-terraform-workspace" / "update-terraform-workspace" / "delete-terraform-workspace" / "check-terraform-workspace")

Creates an Organization on the linked Terraform Cloud/Enterprise.
  - create-terraform-organization : accepts tf_organization_name (organization
    name) and email_address, and creates the Organization on Terraform
    Cloud/Enterprise.

  - update-terraform-organization : accepts tf_organization_name (name of the
    organization to update) and email_address, and updates the Organization
    registered on Terraform Cloud/Enterprise.

  - delete-terraform-organization : accepts tf_organization_name (name of the
    organization to delete) and deletes the Organization registered on
    Terraform Cloud/Enterprise.

  - check-terraform-organization : accepts tf_organization_name (name of the
    organization to check) and checks the linkage status of that Organization.

  - create-terraform-workspace : accepts tf_organization_name (name of the
    organization in which to create the Workspace), tf_workspace_name
    (Workspace name) and terraform_version (Terraform version, optional), and
    creates the Workspace on Terraform Cloud/Enterprise. If terraform_version
    is omitted, the latest version is applied automatically.

  - update-terraform-workspace : accepts tf_organization_name (organization
    name), tf_workspace_name (name of the Workspace to update) and
    terraform_version (Terraform version), and updates the Workspace
    registered on Terraform Cloud/Enterprise.

  - delete-terraform-workspace : accepts tf_organization_name (organization
    name) and tf_workspace_name (name of the Workspace to delete), and deletes
    the Workspace registered on Terraform Cloud/Enterprise.

  - check-terraform-workspace : accepts tf_organization_name (organization
    name) and tf_workspace_name (name of the Workspace to check) and checks
    the linkage status of that Workspace.

Running them requires permission on the Organization management menu
(organization_list_terraform_cloud_ep) and the Workspace management menu
(workspace_list_terraform_cloud_ep), so each is specified in the @tool
decorator's required_menu.

ita_api_mcp_server relies on the authentication proxy in front of it, which
injects "User-Id" / "Roles" headers. Therefore, when calling the downstream
API, we forward the "User-Id" / "Roles" headers received on the incoming
request as-is.
The downstream API path used is
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/organization/" (POST) and
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/organization/{tf_organization_name}/" (PATCH / DELETE) and
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/organization/{tf_organization_name}/check/" (GET) and
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/workspace/{tf_organization_name}/" (POST) and
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/workspace/{tf_organization_name}/{tf_workspace_name}/" (PATCH / DELETE) and
"/api/{organization_id}/workspaces/{workspace_id}/ita/terraform/organization/{tf_organization_name}/{tf_workspace_name}/check/" (GET).
"""
import os
from urllib.parse import quote

import requests
from flask import g

from libs import tool, HTTPException, build_forward_headers, get_downstream_timeout

# create / update / delete / check-terraform-organizationの実行に必要なメニューのmenu_name_rest
# menu_name_rest of the menu required to run create / update / delete / check-terraform-organization
_REQUIRED_MENU_ORGANIZATION = [
    "organization_list_terraform_cloud_ep",
]

# create / update / delete / check-terraform-workspaceの実行に必要なメニューのmenu_name_rest
# menu_name_rest of the menu required to run create / update / delete / check-terraform-workspace
_REQUIRED_MENU_WORKSPACE = [
    "workspace_list_terraform_cloud_ep",
]


@tool(
    name="create-terraform-organization",
    description="Create an Organization on the linked Terraform Cloud/Enterprise.",
    input_schema={
        "type": "object",
        "properties": {
            "tf_organization_name": {
                "type": "string",
                "description": "Organization name to create on Terraform Cloud/Enterprise"
            },
            "email_address": {
                "type": "string",
                "description": "Email address of the Organization"
            }
        },
        "required": ["tf_organization_name", "email_address"]
    },
    required_menu=_REQUIRED_MENU_ORGANIZATION,
    profile=["AgenticAI"]
)
def tool_create_terraform_organization(arguments: dict, payload: dict) -> dict:
    """
    連携しているTerraform Cloud/EnterpriseにOrganizationを作成する

    Create an Organization on the linked Terraform Cloud/Enterprise.

    Parameters:
        arguments (dict): ツールの引数
            - tf_organization_name (str): 作成するOrganization名
              / Organization name to create
            - email_address (str): OrganizationのEメールアドレス
              / email address of the Organization
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: Organization作成結果
            - result: APIレスポンス / the response returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - tf_organization_name (str): 作成したOrganization名 / created organization name

    Raises:
        Exception: 必須引数が指定されていない場合 / if a required argument is missing
        HTTPException: Organizationの作成に失敗した場合 / if creating the organization fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    tf_organization_name = arguments.get("tf_organization_name", "")
    email_address = arguments.get("email_address", "")

    if not tf_organization_name:
        raise Exception("tf_organization_name is required")
    if not email_address:
        raise Exception("email_address is required")

    g.applogger.info(f'Parameter tf_organization_name={tf_organization_name}')

    # このツールが呼び出すのは "/ita/terraform/organization/" というITA自身のAPI
    # (ita_api_organization)側のエンドポイントであるため、環境変数
    # ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # This tool calls the "/ita/terraform/organization/" endpoint of ITA's own API
    # (ita_api_organization), so it uses the ITA_API_ORAGANIZATION_HOST /
    # ITA_API_ORAGANIZATION_PORT environment variables
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    url = "http://{}:{}/api/{}/workspaces/{}/ita/terraform/organization/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id
    )

    request_body = {
        "tf_organization_name": tf_organization_name,
        "email_address": email_address
    }

    # 転送用ヘッダーを組み立てる(POSTでボディを送るため"Content-Type"も付与する)
    # Build the headers to forward (also adds "Content-Type" since this is a POST with a body)
    headers = build_forward_headers(method="POST")

    # ITAのAPIへOrganization作成のPOSTリクエストを送信する
    # Send a POST request to ITA's API to create the organization
    req = requests.post(url, json=request_body, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to create terraform organization: {} - {}".format(req.status_code, req.text))
        raise HTTPException("create-terraform-organization", req)

    # 正常時はAPIのレスポンスをそのまま結果として返す
    # On success, return the API response as the result
    return {
        "result": req.json(),
        "message": "Terraform organization created successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "tf_organization_name": tf_organization_name
    }


@tool(
    name="update-terraform-organization",
    description="Update an Organization registered on the linked Terraform Cloud/Enterprise.",
    input_schema={
        "type": "object",
        "properties": {
            "tf_organization_name": {
                "type": "string",
                "description": "Name of the Terraform Organization to update"
            },
            "email_address": {
                "type": "string",
                "description": "New email address of the Organization"
            }
        },
        "required": ["tf_organization_name", "email_address"]
    },
    required_menu=_REQUIRED_MENU_ORGANIZATION,
    profile=["AgenticAI"]
)
def tool_update_terraform_organization(arguments: dict, payload: dict) -> dict:
    """
    連携しているTerraform Cloud/Enterpriseに登録されているOrganizationを更新する

    Update an Organization registered on the linked Terraform Cloud/Enterprise.

    Parameters:
        arguments (dict): ツールの引数
            - tf_organization_name (str): 更新対象のOrganization名
              / name of the Organization to update
            - email_address (str): 更新後のEメールアドレス
              / new email address of the Organization
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: Organization更新結果
            - result: APIレスポンス / the response returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - tf_organization_name (str): 更新したOrganization名 / updated organization name

    Raises:
        Exception: 必須引数が指定されていない場合 / if a required argument is missing
        HTTPException: Organizationの更新に失敗した場合 / if updating the organization fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    tf_organization_name = arguments.get("tf_organization_name", "")
    email_address = arguments.get("email_address", "")

    if not tf_organization_name:
        raise Exception("tf_organization_name is required")
    if not email_address:
        raise Exception("email_address is required")

    g.applogger.info(f'Parameter tf_organization_name={tf_organization_name}')

    # create-terraform-organization と同じITA自身のAPI(ita_api_organization)を呼び出すため、
    # 同じ環境変数 ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # Calls the same ITA's own API (ita_api_organization) as create-terraform-organization,
    # so the same ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT
    # environment variables are used
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    url = "http://{}:{}/api/{}/workspaces/{}/ita/terraform/organization/{}/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id, quote(str(tf_organization_name), safe="")
    )

    request_body = {
        "email_address": email_address
    }

    # 転送用ヘッダーを組み立てる(PATCHでボディを送るため"Content-Type"も付与する)
    # Build the headers to forward (also adds "Content-Type" since this is a PATCH with a body)
    headers = build_forward_headers(method="PATCH")

    # ITAのAPIへOrganization更新のPATCHリクエストを送信する
    # Send a PATCH request to ITA's API to update the organization
    req = requests.patch(url, json=request_body, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to update terraform organization: {} - {}".format(req.status_code, req.text))
        raise HTTPException("update-terraform-organization", req)

    # 正常時はAPIのレスポンスをそのまま結果として返す
    # On success, return the API response as the result
    return {
        "result": req.json(),
        "message": "Terraform organization updated successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "tf_organization_name": tf_organization_name
    }


@tool(
    name="delete-terraform-organization",
    description="Delete an Organization registered on the linked Terraform Cloud/Enterprise.",
    input_schema={
        "type": "object",
        "properties": {
            "tf_organization_name": {
                "type": "string",
                "description": "Name of the Terraform Organization to delete"
            }
        },
        "required": ["tf_organization_name"]
    },
    required_menu=_REQUIRED_MENU_ORGANIZATION,
    profile=["AgenticAI"]
)
def tool_delete_terraform_organization(arguments: dict, payload: dict) -> dict:
    """
    連携しているTerraform Cloud/Enterpriseに登録されているOrganizationを削除する

    Delete an Organization registered on the linked Terraform Cloud/Enterprise.

    Parameters:
        arguments (dict): ツールの引数
            - tf_organization_name (str): 削除対象のOrganization名
              / name of the Organization to delete
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: Organization削除結果
            - result: APIレスポンス / the response returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - tf_organization_name (str): 削除したOrganization名 / deleted organization name

    Raises:
        Exception: 必須引数が指定されていない場合 / if a required argument is missing
        HTTPException: Organizationの削除に失敗した場合 / if deleting the organization fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    tf_organization_name = arguments.get("tf_organization_name", "")

    if not tf_organization_name:
        raise Exception("tf_organization_name is required")

    g.applogger.info(f'Parameter tf_organization_name={tf_organization_name}')

    # create-terraform-organization と同じITA自身のAPI(ita_api_organization)を呼び出すため、
    # 同じ環境変数 ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # Calls the same ITA's own API (ita_api_organization) as create-terraform-organization,
    # so the same ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT
    # environment variables are used
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    url = "http://{}:{}/api/{}/workspaces/{}/ita/terraform/organization/{}/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id, quote(str(tf_organization_name), safe="")
    )

    # 転送用ヘッダーを組み立てる(DELETEはボディを送らないため"Content-Type"は付与されない)
    # Build the headers to forward (no "Content-Type" is added since DELETE sends no body)
    headers = build_forward_headers(method="DELETE")

    # ITAのAPIへOrganization削除のDELETEリクエストを送信する
    # Send a DELETE request to ITA's API to delete the organization
    req = requests.delete(url, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to delete terraform organization: {} - {}".format(req.status_code, req.text))
        raise HTTPException("delete-terraform-organization", req)

    # 正常時はAPIのレスポンスをそのまま結果として返す
    # On success, return the API response as the result
    return {
        "result": req.json(),
        "message": "Terraform organization deleted successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "tf_organization_name": tf_organization_name
    }


@tool(
    name="check-terraform-organization",
    description="Check the linkage status of an Organization on the linked Terraform Cloud/Enterprise.",
    input_schema={
        "type": "object",
        "properties": {
            "tf_organization_name": {
                "type": "string",
                "description": "Name of the Terraform Organization to check"
            }
        },
        "required": ["tf_organization_name"]
    },
    required_menu=_REQUIRED_MENU_ORGANIZATION,
    profile=["AgenticAI", "LLMEditor"]
)
def tool_check_terraform_organization(arguments: dict, payload: dict) -> dict:
    """
    対象のOrganizationの連携状態を確認する

    Check the linkage status of the target Organization.

    Parameters:
        arguments (dict): ツールの引数
            - tf_organization_name (str): 確認対象のOrganization名
              / name of the Organization to check
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: Organization連携状態の確認結果
            - result: APIレスポンス / the response returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - tf_organization_name (str): 確認したOrganization名 / checked organization name

    Raises:
        Exception: 必須引数が指定されていない場合 / if a required argument is missing
        HTTPException: 連携状態の確認に失敗した場合 / if checking the linkage status fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    tf_organization_name = arguments.get("tf_organization_name", "")

    if not tf_organization_name:
        raise Exception("tf_organization_name is required")

    g.applogger.info(f'Parameter tf_organization_name={tf_organization_name}')

    # create-terraform-organization と同じITA自身のAPI(ita_api_organization)を呼び出すため、
    # 同じ環境変数 ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # Calls the same ITA's own API (ita_api_organization) as create-terraform-organization,
    # so the same ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT
    # environment variables are used
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    url = "http://{}:{}/api/{}/workspaces/{}/ita/terraform/organization/{}/check/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id, quote(str(tf_organization_name), safe="")
    )

    # 転送用ヘッダーを組み立てる
    # Build the headers to forward
    headers = build_forward_headers(method="GET")

    # ITAのAPIへOrganization連携状態確認のGETリクエストを送信する
    # Send a GET request to ITA's API to check the organization linkage status
    req = requests.get(url, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to check terraform organization: {} - {}".format(req.status_code, req.text))
        raise HTTPException("check-terraform-organization", req)

    # 正常時はAPIのレスポンスをそのまま結果として返す
    # On success, return the API response as the result
    return {
        "result": req.json(),
        "message": "Terraform organization checked successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "tf_organization_name": tf_organization_name
    }


@tool(
    name="create-terraform-workspace",
    description=(
        "Create a Workspace in an Organization on the linked Terraform Cloud/Enterprise. "
        "If terraform_version is omitted, the latest version is applied automatically."
    ),
    input_schema={
        "type": "object",
        "properties": {
            "tf_organization_name": {
                "type": "string",
                "description": "Name of the Terraform Organization in which to create the Workspace"
            },
            "tf_workspace_name": {
                "type": "string",
                "description": "Workspace name to create on Terraform Cloud/Enterprise"
            },
            "terraform_version": {
                "type": "string",
                "description": "Terraform version (e.g. 1.0.0). Optional; the latest version is applied if omitted."
            }
        },
        "required": ["tf_organization_name", "tf_workspace_name"]
    },
    required_menu=_REQUIRED_MENU_WORKSPACE,
    profile=["AgenticAI"]
)
def tool_create_terraform_workspace(arguments: dict, payload: dict) -> dict:
    """
    連携しているTerraform Cloud/EnterpriseにWorkspaceを作成する

    Create a Workspace on the linked Terraform Cloud/Enterprise.

    Parameters:
        arguments (dict): ツールの引数
            - tf_organization_name (str): Workspaceを作成するOrganization名
              / name of the Organization in which to create the Workspace
            - tf_workspace_name (str): 作成するWorkspace名 / Workspace name to create
            - terraform_version (str, optional): Terraformのバージョン。省略時は
              最新のバージョンが適用される
              / Terraform version; the latest version is applied if omitted
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: Workspace作成結果
            - result: APIレスポンス / the response returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - tf_organization_name (str): Organization名 / organization name
            - tf_workspace_name (str): 作成したWorkspace名 / created Workspace name

    Raises:
        Exception: 必須引数が指定されていない場合 / if a required argument is missing
        HTTPException: Workspaceの作成に失敗した場合 / if creating the Workspace fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    tf_organization_name = arguments.get("tf_organization_name", "")
    tf_workspace_name = arguments.get("tf_workspace_name", "")
    terraform_version = arguments.get("terraform_version")

    if not tf_organization_name:
        raise Exception("tf_organization_name is required")
    if not tf_workspace_name:
        raise Exception("tf_workspace_name is required")

    g.applogger.info(
        f'Parameter tf_organization_name={tf_organization_name}, tf_workspace_name={tf_workspace_name}'
    )

    # create-terraform-organization と同じITA自身のAPI(ita_api_organization)を呼び出すため、
    # 同じ環境変数 ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # Calls the same ITA's own API (ita_api_organization) as create-terraform-organization,
    # so the same ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT
    # environment variables are used
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    url = "http://{}:{}/api/{}/workspaces/{}/ita/terraform/workspace/{}/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id, quote(str(tf_organization_name), safe="")
    )

    request_body = {
        "tf_workspace_name": tf_workspace_name
    }
    # terraform_versionは指定された場合のみ送信する(未指定時はAPI側で最新バージョンが適用される)
    # Only send terraform_version when given (the API applies the latest version otherwise)
    if terraform_version:
        request_body["terraform_version"] = terraform_version

    # 転送用ヘッダーを組み立てる(POSTでボディを送るため"Content-Type"も付与する)
    # Build the headers to forward (also adds "Content-Type" since this is a POST with a body)
    headers = build_forward_headers(method="POST")

    # ITAのAPIへWorkspace作成のPOSTリクエストを送信する
    # Send a POST request to ITA's API to create the Workspace
    req = requests.post(url, json=request_body, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to create terraform workspace: {} - {}".format(req.status_code, req.text))
        raise HTTPException("create-terraform-workspace", req)

    # 正常時はAPIのレスポンスをそのまま結果として返す
    # On success, return the API response as the result
    return {
        "result": req.json(),
        "message": "Terraform workspace created successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "tf_organization_name": tf_organization_name,
        "tf_workspace_name": tf_workspace_name
    }


@tool(
    name="update-terraform-workspace",
    description="Update a Workspace registered on the linked Terraform Cloud/Enterprise (e.g. change its Terraform version).",
    input_schema={
        "type": "object",
        "properties": {
            "tf_organization_name": {
                "type": "string",
                "description": "Name of the Terraform Organization that the Workspace belongs to"
            },
            "tf_workspace_name": {
                "type": "string",
                "description": "Name of the Terraform Workspace to update"
            },
            "terraform_version": {
                "type": "string",
                "description": "New Terraform version (e.g. 1.0.0)"
            }
        },
        "required": ["tf_organization_name", "tf_workspace_name", "terraform_version"]
    },
    required_menu=_REQUIRED_MENU_WORKSPACE,
    profile=["AgenticAI"]
)
def tool_update_terraform_workspace(arguments: dict, payload: dict) -> dict:
    """
    連携しているTerraform Cloud/Enterpriseに登録されているWorkspaceを更新する

    Update a Workspace registered on the linked Terraform Cloud/Enterprise.

    Parameters:
        arguments (dict): ツールの引数
            - tf_organization_name (str): Workspaceが属するOrganization名
              / name of the Organization that the Workspace belongs to
            - tf_workspace_name (str): 更新対象のWorkspace名
              / name of the Workspace to update
            - terraform_version (str): 更新後のTerraformのバージョン
              / new Terraform version
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: Workspace更新結果
            - result: APIレスポンス / the response returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - tf_organization_name (str): Organization名 / organization name
            - tf_workspace_name (str): 更新したWorkspace名 / updated Workspace name

    Raises:
        Exception: 必須引数が指定されていない場合 / if a required argument is missing
        HTTPException: Workspaceの更新に失敗した場合 / if updating the Workspace fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    tf_organization_name = arguments.get("tf_organization_name", "")
    tf_workspace_name = arguments.get("tf_workspace_name", "")
    terraform_version = arguments.get("terraform_version", "")

    if not tf_organization_name:
        raise Exception("tf_organization_name is required")
    if not tf_workspace_name:
        raise Exception("tf_workspace_name is required")
    if not terraform_version:
        raise Exception("terraform_version is required")

    g.applogger.info(
        f'Parameter tf_organization_name={tf_organization_name}, tf_workspace_name={tf_workspace_name}'
    )

    # create-terraform-organization と同じITA自身のAPI(ita_api_organization)を呼び出すため、
    # 同じ環境変数 ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # Calls the same ITA's own API (ita_api_organization) as create-terraform-organization,
    # so the same ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT
    # environment variables are used
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    url = "http://{}:{}/api/{}/workspaces/{}/ita/terraform/workspace/{}/{}/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id,
        quote(str(tf_organization_name), safe=""), quote(str(tf_workspace_name), safe="")
    )

    request_body = {
        "terraform_version": terraform_version
    }

    # 転送用ヘッダーを組み立てる(PATCHでボディを送るため"Content-Type"も付与する)
    # Build the headers to forward (also adds "Content-Type" since this is a PATCH with a body)
    headers = build_forward_headers(method="PATCH")

    # ITAのAPIへWorkspace更新のPATCHリクエストを送信する
    # Send a PATCH request to ITA's API to update the Workspace
    req = requests.patch(url, json=request_body, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to update terraform workspace: {} - {}".format(req.status_code, req.text))
        raise HTTPException("update-terraform-workspace", req)

    # 正常時はAPIのレスポンスをそのまま結果として返す
    # On success, return the API response as the result
    return {
        "result": req.json(),
        "message": "Terraform workspace updated successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "tf_organization_name": tf_organization_name,
        "tf_workspace_name": tf_workspace_name
    }


@tool(
    name="delete-terraform-workspace",
    description="Delete a Workspace registered on the linked Terraform Cloud/Enterprise.",
    input_schema={
        "type": "object",
        "properties": {
            "tf_organization_name": {
                "type": "string",
                "description": "Name of the Terraform Organization that the Workspace belongs to"
            },
            "tf_workspace_name": {
                "type": "string",
                "description": "Name of the Terraform Workspace to delete"
            }
        },
        "required": ["tf_organization_name", "tf_workspace_name"]
    },
    required_menu=_REQUIRED_MENU_WORKSPACE,
    profile=["AgenticAI"]
)
def tool_delete_terraform_workspace(arguments: dict, payload: dict) -> dict:
    """
    連携しているTerraform Cloud/Enterpriseに登録されているWorkspaceを削除する

    Delete a Workspace registered on the linked Terraform Cloud/Enterprise.

    Parameters:
        arguments (dict): ツールの引数
            - tf_organization_name (str): Workspaceが属するOrganization名
              / name of the Organization that the Workspace belongs to
            - tf_workspace_name (str): 削除対象のWorkspace名
              / name of the Workspace to delete
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: Workspace削除結果
            - result: APIレスポンス / the response returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - tf_organization_name (str): Organization名 / organization name
            - tf_workspace_name (str): 削除したWorkspace名 / deleted Workspace name

    Raises:
        Exception: 必須引数が指定されていない場合 / if a required argument is missing
        HTTPException: Workspaceの削除に失敗した場合 / if deleting the Workspace fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    tf_organization_name = arguments.get("tf_organization_name", "")
    tf_workspace_name = arguments.get("tf_workspace_name", "")

    if not tf_organization_name:
        raise Exception("tf_organization_name is required")
    if not tf_workspace_name:
        raise Exception("tf_workspace_name is required")

    g.applogger.info(
        f'Parameter tf_organization_name={tf_organization_name}, tf_workspace_name={tf_workspace_name}'
    )

    # create-terraform-organization と同じITA自身のAPI(ita_api_organization)を呼び出すため、
    # 同じ環境変数 ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # Calls the same ITA's own API (ita_api_organization) as create-terraform-organization,
    # so the same ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT
    # environment variables are used
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    url = "http://{}:{}/api/{}/workspaces/{}/ita/terraform/workspace/{}/{}/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id,
        quote(str(tf_organization_name), safe=""), quote(str(tf_workspace_name), safe="")
    )

    # 転送用ヘッダーを組み立てる(DELETEはボディを送らないため"Content-Type"は付与されない)
    # Build the headers to forward (no "Content-Type" is added since DELETE sends no body)
    headers = build_forward_headers(method="DELETE")

    # ITAのAPIへWorkspace削除のDELETEリクエストを送信する
    # Send a DELETE request to ITA's API to delete the Workspace
    req = requests.delete(url, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to delete terraform workspace: {} - {}".format(req.status_code, req.text))
        raise HTTPException("delete-terraform-workspace", req)

    # 正常時はAPIのレスポンスをそのまま結果として返す
    # On success, return the API response as the result
    return {
        "result": req.json(),
        "message": "Terraform workspace deleted successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "tf_organization_name": tf_organization_name,
        "tf_workspace_name": tf_workspace_name
    }


@tool(
    name="check-terraform-workspace",
    description="Check the linkage status of a Workspace on the linked Terraform Cloud/Enterprise.",
    input_schema={
        "type": "object",
        "properties": {
            "tf_organization_name": {
                "type": "string",
                "description": "Name of the Terraform Organization that the Workspace belongs to"
            },
            "tf_workspace_name": {
                "type": "string",
                "description": "Name of the Terraform Workspace to check"
            }
        },
        "required": ["tf_organization_name", "tf_workspace_name"]
    },
    required_menu=_REQUIRED_MENU_WORKSPACE,
    profile=["AgenticAI", "LLMEditor"]
)
def tool_check_terraform_workspace(arguments: dict, payload: dict) -> dict:
    """
    対象のWorkspaceの連携状態を確認する

    Check the linkage status of the target Workspace.

    Parameters:
        arguments (dict): ツールの引数
            - tf_organization_name (str): Workspaceが属するOrganization名
              / name of the Organization that the Workspace belongs to
            - tf_workspace_name (str): 確認対象のWorkspace名
              / name of the Workspace to check
        payload (dict): 呼び出しコンテキスト情報
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id

    Returns:
        dict: Workspace連携状態の確認結果
            - result: APIレスポンス / the response returned by the API
            - message (str): 処理結果メッセージ / result message
            - organization_id (str): オーガナイゼーションID / organization id
            - workspace_id (str): ワークスペースID / workspace id
            - tf_organization_name (str): Organization名 / organization name
            - tf_workspace_name (str): 確認したWorkspace名 / checked Workspace name

    Raises:
        Exception: 必須引数が指定されていない場合 / if a required argument is missing
        HTTPException: 連携状態の確認に失敗した場合 / if checking the linkage status fails
    """
    organization_id = payload.get("organization_id")
    workspace_id = payload.get("workspace_id")
    tf_organization_name = arguments.get("tf_organization_name", "")
    tf_workspace_name = arguments.get("tf_workspace_name", "")

    if not tf_organization_name:
        raise Exception("tf_organization_name is required")
    if not tf_workspace_name:
        raise Exception("tf_workspace_name is required")

    g.applogger.info(
        f'Parameter tf_organization_name={tf_organization_name}, tf_workspace_name={tf_workspace_name}'
    )

    # create-terraform-organization と同じITA自身のAPI(ita_api_organization)を呼び出すため、
    # 同じ環境変数 ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT を使用する
    #
    # Calls the same ITA's own API (ita_api_organization) as create-terraform-organization,
    # so the same ITA_API_ORAGANIZATION_HOST / ITA_API_ORAGANIZATION_PORT
    # environment variables are used
    ita_api_host = os.getenv("ITA_API_ORAGANIZATION_HOST")
    ita_api_port = os.getenv("ITA_API_ORAGANIZATION_PORT")
    # プロトコルは常にhttp固定とする(ITAサービス間通信はhttpを使用する)
    # Protocol is always fixed to http (inter-service communication within ITA uses http)
    # 注意: このAPIのパスは "terraform/workspace/" ではなく "terraform/organization/" で始まる
    # Note: this API's path starts with "terraform/organization/", not "terraform/workspace/"
    url = "http://{}:{}/api/{}/workspaces/{}/ita/terraform/organization/{}/{}/check/".format(
        ita_api_host, ita_api_port, organization_id, workspace_id,
        quote(str(tf_organization_name), safe=""), quote(str(tf_workspace_name), safe="")
    )

    # 転送用ヘッダーを組み立てる
    # Build the headers to forward
    headers = build_forward_headers(method="GET")

    # ITAのAPIへWorkspace連携状態確認のGETリクエストを送信する
    # Send a GET request to ITA's API to check the Workspace linkage status
    req = requests.get(url, headers=headers, timeout=get_downstream_timeout())

    # ステータスコードが200以外の場合は異常終了として例外を発生させる
    # If the status code is not 200, treat it as a failure and raise an exception
    if req.status_code != 200:
        g.applogger.info("Failed to check terraform workspace: {} - {}".format(req.status_code, req.text))
        raise HTTPException("check-terraform-workspace", req)

    # 正常時はAPIのレスポンスをそのまま結果として返す
    # On success, return the API response as the result
    return {
        "result": req.json(),
        "message": "Terraform workspace checked successfully.",
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "tf_organization_name": tf_organization_name,
        "tf_workspace_name": tf_workspace_name
    }

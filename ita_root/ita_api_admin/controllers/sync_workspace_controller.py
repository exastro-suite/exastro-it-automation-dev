# Copyright 2027 NEC Corporation#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""
controller
sync_workspace
ワークスペース間の同期(T_WORKSPACE_SYNC_LOG)
"""
import datetime
import json
import os

import pytz
from flask import g

from common_libs.api import api_filter_admin
from common_libs.common.dbconnect import *  # noqa: F403
from common_libs.common.exception import AppException
from common_libs.common.util import get_timestamp, datetime_to_str
from common_libs.common.menu_permission import (
    check_menu_info, check_auth_menu, check_export_menu_permission, check_import_menu_permission
)

# T_WORKSPACE_SYNC_LOG.STATUS
SYNC_STATUS_WAITING = "1"  # 実行待ち

T_WORKSPACE_SYNC_LOG = "T_WORKSPACE_SYNC_LOG"
T_WORKSPACE_SYNC_LOG_JNL = "T_WORKSPACE_SYNC_LOG_JNL"


@api_filter_admin
def sync_workspace_create(organization_id, body=None):  # noqa: E501
    """sync_workspace_create

    ワークスペース間同期を登録する # noqa: E501

    :param organization_id: OrganizationID
    :type organization_id: str
    :param body:
    :type body: dict | bytes

    :rtype: InlineResponse202
    """
    g.ORGANIZATION_ID = organization_id
    # set log environ format
    g.applogger.set_env_message()

    # ワークスペースにあるテーブル名
    t_dp_mode = 'T_DP_MODE'
    t_dp_abolished_type = 'T_DP_ABOLISHED_TYPE'
    t_dp_journal_type = 'T_DP_JOURNAL_TYPE'

    org_db = DBConnectOrg(organization_id)  # noqa: F405
    try:
        from_workspace_id = body["from_workspace_id"]
        to_workspace_id = body["to_workspace_id"]

        # 同期元ワークスペースが存在しない、または廃止済みでないかのチェック
        if not org_db.get_wsdb_connect_info(from_workspace_id):
            raise AppException("490-02005", ["from_workspace_id"], ["from_workspace_id"])

        # 同期先ワークスペースが存在しない、または廃止済みでないかのチェック
        if not org_db.get_wsdb_connect_info(to_workspace_id):
            raise AppException("490-02005", ["to_workspace_id"], ["to_workspace_id"])

        from_ws_db = DBConnectWs(from_workspace_id)  # noqa: F405
        try:
            # 同期元（エクスポート元）から各パラメータのマスタの値(廃止されていないもの)を取得する
            master_values = {
                "mode": _get_master_row_ids(from_ws_db, t_dp_mode),
                "abolished_type": _get_master_row_ids(from_ws_db, t_dp_abolished_type),
                "journal_type": _get_master_row_ids(from_ws_db, t_dp_journal_type),
            }

            # リクエストボディのチェック
            params = _check_request_body(body, master_values)
        except Exception:
            from_ws_db.db_disconnect()
            raise

        try:
            # 同期元のメニューのロール権限チェック(from_ws_dbはチェック内で切断される)
            _check_workspace_menu_permission(
                from_workspace_id, from_ws_db, "menu_export", params["menu"], check_export_menu_permission)
        finally:
            from_ws_db.db_disconnect()

        to_ws_db = DBConnectWs(to_workspace_id)  # noqa: F405
        try:
            # 同期先のメニューのロール権限チェック(to_ws_dbはチェック内で切断される)
            _check_workspace_menu_permission(
                to_workspace_id, to_ws_db, "menu_import", params["menu"], check_import_menu_permission)
        finally:
            to_ws_db.db_disconnect()

        # json_storage_itemは現行のメニューエクスポートと同じく、リクエストのbody(メニュー一覧など)をそのまま保持する
        json_storage_item = {
            "mode": params["mode"],
            "specified_timestamp": params["specified_timestamp"],
            "abolished_type": params["abolished_type"],
            "journal_type": params["journal_type"],
            "menu": params["menu"],
        }

        data = {
            "STATUS": SYNC_STATUS_WAITING,
            "FROM_WORKSPACE_ID": from_workspace_id,
            "TO_WORKSPACE_ID": to_workspace_id,
            "MODE": params["mode"],
            "ABOLISHED_TYPE": params["abolished_type"],
            "JOURNAL_TYPE": params["journal_type"],
            "SPECIFIED_TIME": params["specified_time"],
            "EXECUTION_USER": g.USER_ID,
            "LANGUAGE": g.LANGUAGE,
            "JSON_STORAGE_ITEM": json.dumps(json_storage_item, ensure_ascii=False),
            "REGISTER_TIMESTAMP": get_timestamp(),
            "DISUSE_FLAG": "0",
            "LAST_UPDATE_USER": g.USER_ID,
        }

        org_db.db_transaction_start()
        result = org_db.table_insert(T_WORKSPACE_SYNC_LOG, data, "SYNC_ID", True)
        if result is False:
            raise AppException("999-00003", [organization_id, "INSERT " + T_WORKSPACE_SYNC_LOG, "insert failed"], [])
        org_db.db_transaction_end(True)
    except Exception:
        org_db.db_transaction_end(False)
        raise
    finally:
        org_db.db_disconnect()

    return {"sync_id": data["SYNC_ID"], "status": SYNC_STATUS_WAITING}, "", "000-00000", 202


# 検索条件に指定できるクエリパラメータ(パラメータ名 -> 比較するカラム名のリスト。複数カラムの場合はいずれかに一致すればよい)
SEARCH_COLUMNS = {
    "sync_id": ["SYNC_ID"],
    "status": ["STATUS"],
    "from_workspace_id": ["FROM_WORKSPACE_ID"],
    "to_workspace_id": ["TO_WORKSPACE_ID"],
    "workspace_id": ["FROM_WORKSPACE_ID", "TO_WORKSPACE_ID"],
    "execution_no": ["EXPORT_EXECUTION_NO", "IMPORT_EXECUTION_NO"],
    "execution_user": ["EXECUTION_USER"],
}


@api_filter_admin
def sync_workspace_list(
    organization_id, sync_id=None, status=None, from_workspace_id=None, to_workspace_id=None, workspace_id=None,
    execution_no=None, execution_user=None, register_timestamp_from=None, register_timestamp_to=None
):  # noqa: E501
    """sync_workspace_list

    ワークスペース間の同期履歴の一覧を取得する(登録日時の新しい順)
    クエリパラメータが指定された場合は、すべての条件に一致するものだけを返す # noqa: E501

    :param organization_id: OrganizationID
    :type organization_id: str
    :param sync_id: ワークスペース間の同期履歴のID(完全一致)
    :type sync_id: str
    :param status: ステータス(完全一致)
    :type status: str
    :param from_workspace_id: 同期元のワークスペースID(完全一致)
    :type from_workspace_id: str
    :param to_workspace_id: 同期先のワークスペースID(完全一致)
    :type to_workspace_id: str
    :param workspace_id: ワークスペースID(同期元または同期先が一致)
    :type workspace_id: str
    :param execution_no: 実行No(エクスポートまたはインポートの実行Noが一致)
    :type execution_no: str
    :param execution_user: 登録したユーザー(完全一致)
    :type execution_user: str
    :param register_timestamp_from: 登録日時の範囲(開始。この日時を含む。ISO 8601形式)
    :type register_timestamp_from: str
    :param register_timestamp_to: 登録日時の範囲(終了。この日時を含む。ISO 8601形式)
    :type register_timestamp_to: str

    :rtype: InlineResponse200
    """
    g.ORGANIZATION_ID = organization_id
    # set log environ format
    g.applogger.set_env_message()

    conditions = {
        "sync_id": sync_id,
        "status": status,
        "from_workspace_id": from_workspace_id,
        "to_workspace_id": to_workspace_id,
        "workspace_id": workspace_id,
        "execution_no": execution_no,
        "execution_user": execution_user,
    }

    # 検索条件(未指定または空文字のパラメータは対象外。カラム名は固定の対応表から取得する)
    where_list = ["`DISUSE_FLAG` = %s"]
    bind_list = ["0"]
    for param_name, value in conditions.items():
        if value is None or value == "":
            continue
        columns = SEARCH_COLUMNS[param_name]
        where_list.append("(" + " OR ".join("`{}` = %s".format(column) for column in columns) + ")")
        bind_list.extend([value] * len(columns))

    # 登録日時の範囲(開始・終了とも、その日時を含む)
    if register_timestamp_from not in (None, ""):
        where_list.append("`REGISTER_TIMESTAMP` >= %s")
        bind_list.append(_parse_timestamp("register_timestamp_from", register_timestamp_from))
    if register_timestamp_to not in (None, ""):
        where_list.append("`REGISTER_TIMESTAMP` <= %s")
        bind_list.append(_parse_timestamp("register_timestamp_to", register_timestamp_to))

    where = "WHERE " + " AND ".join(where_list) + " ORDER BY `REGISTER_TIMESTAMP` DESC, `SYNC_ID` DESC"

    org_db = DBConnectOrg(organization_id)  # noqa: F405
    try:
        records = org_db.table_select(T_WORKSPACE_SYNC_LOG, where, bind_list)
    finally:
        org_db.db_disconnect()

    return [_format_record(record) for record in records],


@api_filter_admin
def sync_workspace_journal(organization_id, sync_id):  # noqa: E501
    """sync_workspace_journal

    ワークスペース間の同期履歴の変更履歴(T_WORKSPACE_SYNC_LOG_JNL)を、IDを指定して取得する(変更日時の新しい順) # noqa: E501

    :param organization_id: OrganizationID
    :type organization_id: str
    :param sync_id: ワークスペース間の同期履歴のID
    :type sync_id: str

    :rtype: InlineResponse200
    """
    g.ORGANIZATION_ID = organization_id
    # set log environ format
    g.applogger.set_env_message()

    org_db = DBConnectOrg(organization_id)  # noqa: F405
    try:
        # 変更履歴は廃止済みのレコードの履歴も含めて返す
        records = org_db.table_select(
            T_WORKSPACE_SYNC_LOG_JNL,
            "WHERE `SYNC_ID` = %s ORDER BY `JOURNAL_REG_DATETIME` DESC, `JOURNAL_SEQ_NO` DESC",
            [sync_id]
        )
    finally:
        org_db.db_disconnect()

    # 該当する履歴が無い場合は、空のリストを返す
    return [_format_journal_record(record) for record in records],


def _parse_timestamp(key, value):
    """ISO 8601形式の日時を、DBに保存されている日時(TZ環境変数のタイムゾーン)に変換する

    返却する日時のISO形式(UTC)と対になる変換。タイムゾーンの指定が無い場合はUTCとして扱う。

    Arguments:
        key: クエリパラメータ名(エラー時のメッセージに使用)
        value: ISO 8601形式の日時(例: 2025-01-01T00:00:00Z)
    Returns:
        datetime: DBの日時(タイムゾーン無し)
    Raises:
        AppException: 日時として解釈できない場合
    """
    try:
        parsed = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:
        raise AppException("490-02005", [key], [key])

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)

    return parsed.astimezone(pytz.timezone(os.environ.get("TZ", "UTC"))).replace(tzinfo=None)


def _format_record(record):
    """T_WORKSPACE_SYNC_LOGのレコードをAPIの返却形式に整形する

    Arguments:
        record: T_WORKSPACE_SYNC_LOGのレコード
    Returns:
        dict: 返却用のデータ
    """
    json_storage_item = json.loads(record.get("JSON_STORAGE_ITEM") or "{}")

    data = {
        "sync_id": record.get("SYNC_ID"),
        "status": record.get("STATUS"),
        "from_workspace_id": record.get("FROM_WORKSPACE_ID"),
        "to_workspace_id": record.get("TO_WORKSPACE_ID"),
        "mode": record.get("MODE"),
        "specified_timestamp": json_storage_item.get("specified_timestamp"),
        "abolished_type": record.get("ABOLISHED_TYPE"),
        "journal_type": record.get("JOURNAL_TYPE"),
        "file_name": record.get("FILE_NAME"),
        "export_execution_no": record.get("EXPORT_EXECUTION_NO"),
        "import_execution_no": record.get("IMPORT_EXECUTION_NO"),
        "execution_user": record.get("EXECUTION_USER"),
        "note": record.get("NOTE"),
        "register_timestamp": datetime_to_str(record.get("REGISTER_TIMESTAMP")),
        "last_update_timestamp": datetime_to_str(record.get("LAST_UPDATE_TIMESTAMP")),
        "last_update_user": record.get("LAST_UPDATE_USER"),
        "menu": json_storage_item.get("menu", []),
    }

    return data


def _format_journal_record(record):
    """T_WORKSPACE_SYNC_LOG_JNLのレコードをAPIの返却形式に整形する

    Arguments:
        record: T_WORKSPACE_SYNC_LOG_JNLのレコード
    Returns:
        dict: 返却用のデータ
    """
    data = _format_record(record)
    data.update({
        "journal_seq_no": record.get("JOURNAL_SEQ_NO"),
        "journal_reg_datetime": datetime_to_str(record.get("JOURNAL_REG_DATETIME")),
        "journal_action_class": record.get("JOURNAL_ACTION_CLASS"),
    })

    return data


def _check_workspace_menu_permission(workspace_id, ws_db, operation_menu, menu, check_menu_permission):
    """メニューのロール権限チェック

    メニュー一括エクスポート/インポート実行と同じく、次の順にチェックする。
      1. 操作用メニュー(menu_export / menu_import)の存在確認
      2. 操作用メニュー自体に対するロール権限
      3. 対象メニューごとのロール権限

    Arguments:
        workspace_id: ワークスペースID
        ws_db: ワークスペースDBのインスタンス
        operation_menu: 操作用メニュー(menu_export / menu_import)
        menu: 対象メニュー(menu_name_restのリスト)
        check_menu_permission: 権限チェック関数(check_export_menu_permission / check_import_menu_permission)
    """
    # エクスポートorインポートメニュー自体の存在と権限チェック
    check_menu_info(operation_menu, ws_db)
    check_auth_menu(operation_menu, ws_db)
    # エクスポートorインポート実行のための対象メニューの権限チェック
    check_menu_permission(ws_db, menu)


def _get_master_row_ids(ws_db, table_name):
    """マスタテーブルから、廃止されていないレコードのROW_IDのリストを取得する

    Arguments:
        ws_db: ワークスペースDBのインスタンス
        table_name: マスタテーブル名(T_DP_MODE / T_DP_ABOLISHED_TYPE / T_DP_JOURNAL_TYPE)
    Returns:
        list: ROW_IDのリスト(文字列)
    """
    rows = ws_db.table_select(table_name, 'WHERE DISUSE_FLAG = %s', [0])
    return [str(row["ROW_ID"]) for row in rows]


def _check_request_body(body, master_values):
    """リクエストボディの形式チェックと値の整形

    Arguments:
        body: リクエストボディ
        master_values: 同期元ワークスペースのマスタから取得した、指定可能な値のリスト
            {"mode": [...], "abolished_type": [...], "journal_type": [...]}
    Returns:
        dict: チェック済みのパラメータ
    """
    if not isinstance(body, dict):
        raise AppException("400-00002", ["body"], ["body"])

    from_workspace_id = body["from_workspace_id"]
    to_workspace_id = body["to_workspace_id"]

    mode = body["mode"]
    if mode not in master_values["mode"]:
        raise AppException("490-02005", ["mode"], ["mode"])

    # 時刻指定の場合のみ、指定時刻が必須(現行のメニューエクスポートAPIと同じ形式: YYYY/MM/DD hh:mm)
    specified_timestamp = None
    specified_time = None
    if mode == "2":  # 時刻指定
        specified_timestamp = body.get("specified_timestamp")
        if specified_timestamp is None:
            raise AppException("490-02006", ["specified_timestamp"], ["specified_timestamp"])
        try:
            specified_time = datetime.datetime.strptime(specified_timestamp, "%Y/%m/%d %H:%M")
        except Exception:
            raise AppException("490-02005", ["specified_timestamp"], ["specified_timestamp"])

    # 廃止情報
    abolished_type = body["abolished_type"]
    if abolished_type not in master_values["abolished_type"]:
        raise AppException("490-02005", ["abolished_type"], ["abolished_type"])

    # 履歴情報
    journal_type = body["journal_type"]
    if journal_type not in master_values["journal_type"]:
        raise AppException("490-02005", ["journal_type"], ["journal_type"])

    menu = body["menu"]
    if not isinstance(menu, list) or len(menu) == 0 or not all(isinstance(m, str) and len(m) > 0 for m in menu):
        raise AppException("490-02005", ["menu"], ["menu"])
    # 重複排除(現行のメニューエクスポートと同じ)
    menu = list(dict.fromkeys(menu))

    return {
        "from_workspace_id": from_workspace_id,
        "to_workspace_id": to_workspace_id,
        "mode": mode,
        "specified_timestamp": specified_timestamp,
        "specified_time": specified_time,
        "abolished_type": abolished_type,
        "journal_type": journal_type,
        "menu": menu,
    }

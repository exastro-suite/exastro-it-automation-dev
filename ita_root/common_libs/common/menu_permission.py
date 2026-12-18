#   Copyright 2027 NEC Corporation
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

"""
メニュー一括エクスポート/インポートのメニュー単位のロール権限チェック

ita-api-organization(メニュー一括エクスポート/インポートAPI)、ita-api-admin(ワークスペース間同期の登録API)、
各APIコンテナ・バックヤードのメニューの存在確認/ロール権限チェック(check_menu_info / check_auth_menu)から共通で利用する。
権限判定は g.ROLES(リクエストヘッダのRoles)を使用する。
"""

import textwrap

from flask import g

from common_libs.common.dbconnect import DBConnectWs
from common_libs.common.exception import AppException

# メニュー一括エクスポート/インポートで必要な権限（T_COMN_ROLE_MENU_LINK.PRIVILEGE）
# エクスポート: 閲覧のみ以上（バックアップ目的でエクスポートのみ行うロールに書き込み権限を与えずに済むようにする）
# インポート: メンテナンス可以上
EXPORT_PRIVILEGE_LIST = ['0', '1', '2']
IMPORT_PRIVILEGE_LIST = ['0', '1']


def _get_permitted_menu_id_list(objdbca, menu_id_list, privilege_list):
    """
        EXPORT_PERMISSION_CHECK_FLG を考慮して指定の権限のあるメニューIDリストを取得

        - FLAG='0': 権限チェックをスキップ（内部定義メニュー用）
        - FLAG='1' or NULL: privilege_list のいずれかの権限が必要

        ARGS:
            objdbca: DB接クラス DBConnectWs()
            menu_id_list: チェック対象のメニューIDリスト
            privilege_list: 必要な権限（PRIVILEGE）のリスト EXPORT_PRIVILEGE_LIST / IMPORT_PRIVILEGE_LIST
        RETURN:
            権限のあるメニューIDリスト（入力順序を維持）
    """
    if not menu_id_list:
        return []

    # T_COMN_MENU から EXPORT_PERMISSION_CHECK_FLG を取得
    t_comn_menu = 'T_COMN_MENU'
    ret_menu = objdbca.table_select(t_comn_menu, 'WHERE MENU_ID IN %s', [menu_id_list])

    # メニューIDごとにFLAGを保持
    menu_flag_map = {record['MENU_ID']: record.get('EXPORT_PERMISSION_CHECK_FLG') for record in ret_menu}

    # FLAG='0' のメニュー（権限チェックスキップ）と FLAG='1' のメニューに分ける
    skip_check_menu_ids = []
    need_check_menu_ids = []
    for menu_id in menu_id_list:
        flag = menu_flag_map.get(menu_id)
        if flag == '0':
            skip_check_menu_ids.append(menu_id)
        else:
            # FLAG='1' or NULL の場合は権限チェックが必要
            need_check_menu_ids.append(menu_id)

    # FLAG='1' のメニューについて、権限をチェック
    permitted_menu_ids = set()
    if need_check_menu_ids:
        t_comn_role_menu_link = 'T_COMN_ROLE_MENU_LINK'
        role_id_list = g.get('ROLES')

        # 廃止済みの紐付は権限なしとする（get_menu_export_list の通常メニューと同じ条件）
        # ワークスペース作成時に廃止済みで作成される紐付は FLAG='0' のメニューのため、ここでは対象外
        ret_role_menu_link = objdbca.table_select(
            t_comn_role_menu_link,
            'WHERE MENU_ID IN %s AND ROLE_ID IN %s AND PRIVILEGE IN %s AND DISUSE_FLAG = %s ORDER BY MENU_ID',
            [need_check_menu_ids, role_id_list, privilege_list, 0]
        )

        for record in ret_role_menu_link:
            permitted_menu_ids.add(record.get('MENU_ID'))

    # 入力順序を維持しながら、権限のあるメニューのみ返す
    result = []
    for menu_id in menu_id_list:
        if menu_id in skip_check_menu_ids or menu_id in permitted_menu_ids:
            result.append(menu_id)

    return result


def get_denied_menu_rest_set(objdbca, menu_rest_list, privilege_list):
    """
        指定の権限のないメニューRESTIDを一括で取得する

        check_export_menu_permission / check_import_menu_permission と同じ判定条件
        （T_COMN_MENUに存在しないメニュー、EXPORT_PERMISSION_CHECK_FLG='0' のメニューは対象外）

        ARGS:
            objdbca: DB接クラス DBConnectWs()
            menu_rest_list: メニューRESTIDリスト
            privilege_list: 必要な権限（PRIVILEGE）のリスト EXPORT_PRIVILEGE_LIST / IMPORT_PRIVILEGE_LIST
        RETURN:
            権限のないメニューRESTIDのset
    """
    if not menu_rest_list:
        return set()

    ret_menu = objdbca.table_select('T_COMN_MENU', 'WHERE MENU_NAME_REST IN %s', [menu_rest_list])
    menu_id_to_rest = {record.get('MENU_ID'): record.get('MENU_NAME_REST') for record in ret_menu}

    permitted_menu_ids = _get_permitted_menu_id_list(objdbca, list(menu_id_to_rest.keys()), privilege_list)

    return {menu_rest for menu_id, menu_rest in menu_id_to_rest.items() if menu_id not in permitted_menu_ids}


def check_export_menu_permission(objdbca, menu_rest_list):
    """
        メニュー一括エクスポート実行時の権限チェック

        バックアップ目的でエクスポートのみ行うロールもあるため、閲覧のみ以上の権限でエクスポート可能とする
        （インポート時は check_import_menu_permission でメンテナンス可以上を要求する）

        Excel一括エクスポートは対象外（インポート時にunimport_listでチェック）

        EXPORT_PERMISSION_CHECK_FLG='0' のメニューはチェックスキップ（内部定義メニュー）
        それ以外は閲覧のみ以上の権限（PRIVILEGE='0' or '1' or '2'）が必要

        ARGS:
            objdbca: DB接クラス DBConnectWs()
            menu_rest_list: メニューRESTIDリスト
        RETURN:
            なし（権限がない場合は例外を発生）
        RAISES:
            AppException: 権限がないメニューがある場合
    """
    if not menu_rest_list:
        return

    lang = g.get('LANGUAGE')
    t_comn_menu = 'T_COMN_MENU'

    # メニュー情報を取得（メニュー名とMENU_IDを取得）
    ret_menu = objdbca.table_select(t_comn_menu, 'WHERE MENU_NAME_REST IN %s', [menu_rest_list])

    # MENU_NAME_REST → MENU_ID, メニュー名 のマッピング
    menu_rest_to_id = {}
    menu_id_to_name = {}
    for record in ret_menu:
        menu_rest = record.get('MENU_NAME_REST')
        menu_id = record.get('MENU_ID')
        menu_rest_to_id[menu_rest] = menu_id
        menu_name = record.get(f'MENU_NAME_{lang.upper()}')
        menu_id_to_name[menu_id] = menu_name

    # 入力されたメニューRESTIDの順序でMENU_IDリストを作成
    menu_id_list = [menu_rest_to_id[menu_rest] for menu_rest in menu_rest_list if menu_rest in menu_rest_to_id]

    # エクスポート権限のあるメニューIDを取得
    permitted_menu_ids = _get_permitted_menu_id_list(objdbca, menu_id_list, EXPORT_PRIVILEGE_LIST)

    # 権限のないメニューを抽出
    denied_menu_ids = [menu_id for menu_id in menu_id_list if menu_id not in permitted_menu_ids]

    if denied_menu_ids:
        # 権限のないメニュー名をカンマ区切りで結合
        denied_menu_names = [menu_id_to_name.get(menu_id, menu_id) for menu_id in denied_menu_ids]
        denied_menu_names_str = ', '.join(denied_menu_names)

        g.applogger.debug(f"[Export Permission Check] Access denied to menus: {denied_menu_names_str}")

        # エラーメッセージを生成（401-00001が既にメッセージテンプレートを持つ）
        raise AppException("401-00001", [denied_menu_names_str], [denied_menu_names_str])


def check_import_menu_permission(objdbca, menu_rest_list):
    """
        メニュー一括インポート実行時の権限チェック

        Excel一括インポートは対象外（既存のunimport_list機能を使用）

        新規メニュー（T_COMN_MENUに存在しない）はチェックスキップ
        既存メニューのうち、EXPORT_PERMISSION_CHECK_FLG='0' はチェックスキップ（内部定義メニュー）
        それ以外は書き込み権限（PRIVILEGE='0' or '1'）が必要

        ARGS:
            objdbca: DB接クラス DBConnectWs()
            menu_rest_list: メニューRESTIDリスト
        RETURN:
            なし（権限がない場合は例外を発生）
        RAISES:
            AppException: 権限がないメニューがある場合
    """
    if not menu_rest_list:
        return

    lang = g.get('LANGUAGE')
    t_comn_menu = 'T_COMN_MENU'

    # メニュー情報を取得（既存メニューのみ）
    ret_menu = objdbca.table_select(t_comn_menu, 'WHERE MENU_NAME_REST IN %s', [menu_rest_list])

    # 既存メニューのみをチェック対象とする
    existing_menu_info = {}  # menu_id -> (menu_rest, menu_name, flag)
    for record in ret_menu:
        menu_id = record.get('MENU_ID')
        menu_rest = record.get('MENU_NAME_REST')
        menu_name = record.get(f'MENU_NAME_{lang.upper()}')
        flag = record.get('EXPORT_PERMISSION_CHECK_FLG')
        existing_menu_info[menu_id] = (menu_rest, menu_name, flag)

    # 既存メニューがなければチェック不要
    if not existing_menu_info:
        return

    # FLAG='1' のメニューのみチェック対象
    check_target_menu_ids = [menu_id for menu_id, (_, _, flag) in existing_menu_info.items() if flag != '0']

    if not check_target_menu_ids:
        # すべて FLAG='0' ならチェック不要
        return

    # 書き込み権限のあるメニューIDを取得
    permitted_menu_ids = _get_permitted_menu_id_list(objdbca, check_target_menu_ids, IMPORT_PRIVILEGE_LIST)

    # 権限のないメニューを抽出
    denied_menu_ids = [menu_id for menu_id in check_target_menu_ids if menu_id not in permitted_menu_ids]

    if denied_menu_ids:
        # 権限のないメニュー名をカンマ区切りで結合
        denied_menu_names = [existing_menu_info[menu_id][1] for menu_id in denied_menu_ids]
        denied_menu_names_str = ', '.join(denied_menu_names)

        g.applogger.debug(f"[Import Permission Check] Access denied to menus: {denied_menu_names_str}")

        # エラーメッセージを生成（401-00001が既にメッセージテンプレートを持つ）
        raise AppException("401-00001", [denied_menu_names_str], [denied_menu_names_str])


def check_menu_info(menu, wsdb_istc=None):
    """
    check_menu_info

    Arguments:
        menu: menu_name_rest
        wsdb_istc: (class)DBConnectWs Instance
    Returns:
        (dict)T_COMN_MENUの該当レコード
    """
    if not wsdb_istc:
        wsdb_istc = DBConnectWs(g.get('WORKSPACE_ID'))

    menu_record = wsdb_istc.table_select('T_COMN_MENU', 'WHERE `MENU_NAME_REST` = %s AND `DISUSE_FLAG` = %s', [menu, 0])
    if not menu_record:
        log_msg_args = [menu]
        api_msg_args = [menu]
        raise AppException("499-00002", log_msg_args, api_msg_args)  # noqa: F405

    return menu_record


def check_auth_menu(menu, wsdb_istc=None):
    """
    check_auth_menu

    Arguments:
        menu: menu_name_rest
        wsdb_istc: (class)DBConnectWs Instance
    Returns:
        (str) PRIVILEGE value [0: メンテナンス可＋削除可, 1: メンテナンス可, 2: 閲覧のみ]
    """
    if not wsdb_istc:
        wsdb_istc = DBConnectWs(g.get('WORKSPACE_ID'))

    role_id_list = g.get('ROLES')
    prepared_list = list(map(lambda a: "%s", role_id_list))

    query_str = textwrap.dedent("""
        SELECT * FROM `T_COMN_ROLE_MENU_LINK` TAB_A
            LEFT JOIN `T_COMN_MENU` TAB_B ON ( TAB_A.`MENU_ID` = TAB_B.`MENU_ID`)
        WHERE TAB_B.`MENU_NAME_REST` = %s AND
              TAB_A.`ROLE_ID` in ({}) AND
              TAB_A.`DISUSE_FLAG`='0' AND
              TAB_B.`DISUSE_FLAG`='0'
    """).strip().format(",".join(prepared_list))

    data_list = wsdb_istc.sql_execute(query_str, [menu, *role_id_list])

    res = False
    if len(data_list) > 0:
        privileges = list(set([data['PRIVILEGE'] for data in data_list]))
        # 強い権限から判定し結果を返す
        if '0' in privileges:
            return '0'
        elif '1' in privileges:
            return '1'
        elif '2' in privileges:
            return '2'
        else:
            # 対象の権限以外の場合、最後の値を返す
            outside_privilege = [x for x in privileges if x not in ['0', '1', '2']]
            res = outside_privilege[-1]

    if not res:
        log_msg_args = [menu]
        api_msg_args = [menu]
        raise AppException("401-00001", log_msg_args, api_msg_args)  # noqa: F405

    return res

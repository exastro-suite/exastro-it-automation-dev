# Copyright 2024 NEC Corporation#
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

from flask import g

import json
import datetime
import os
import time
import traceback

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from common_libs.common.dbconnect import DBConnectWs
from common_libs.common.util import arrange_stacktrace_format, get_iso_datetime
from common_libs.notification.sub_classes.oase import OASE
from common_libs.oase.const import oaseConst

# 通知ジョブ取得: 未送信(Unsent)の間の試行回数と間隔(秒)のデフォルト値
# LIMITは1回目の取得を含む合計試行回数(1回目+リトライ5回=6回)。
# 性能面と非同期処理(PF側の通知ジョブ送信)の安定性を考慮し、6回・1秒間隔とする。
# 通常のConductorの状態ポーリング(数秒間隔×複数回)より十分短いため、事前通知の処理がこれより遅くなることは考えにくい。
# 環境変数 NOTIFICATION_JOB_GET_RETRY_LIMIT / NOTIFICATION_JOB_GET_RETRY_INTERVAL が指定されている場合はそちらを優先する
NOTIFICATION_JOB_GET_RETRY_LIMIT = 6
NOTIFICATION_JOB_GET_RETRY_INTERVAL = 1


def _get_env_number(name: str, default: int | float, cast: type, minimum: int | float) -> int | float:
    """
    環境変数から数値を取得する（未指定・不正値・最小値未満の場合はデフォルト値）

    Args:
        name (str): 環境変数名
        default (int | float): デフォルト値
        cast (type): int / float
        minimum (int | float): 許容する最小値

    Returns:
        int | float: 設定値
    """
    value = os.environ.get(name)
    if value is None or value == "":
        return default
    try:
        number = cast(value)
    except ValueError:
        g.applogger.warning(f"Invalid environment variable {name}={value}, use default value {default}")
        return default
    if number < minimum:
        g.applogger.warning(f"Invalid environment variable {name}={value}, use default value {default}")
        return default
    return number


def get_servicenow_sys_ids(notification_ids: dict) -> dict:
    """
    事前通知の通知ジョブを取得し、ServiceNowのインシデント登録レスポンスからsys_idを宛先ごとに取得する

    通知ジョブはPFのジョブで非同期に送信されるため、未送信(Unsent)の場合は一定回数再取得する
    ServiceNow以外の通知先のジョブは対象外とする

    Args:
        notification_ids (dict): 事前通知の通知ジョブIDの辞書({"<destination_id>": "<notification_id>"})

    Returns:
        dict: sys_idが取得できた宛先の辞書({"<destination_id>": "<sys_id>"})
            ServiceNow以外の宛先、sys_idが取得できなかった宛先は含まない
    """
    servicenow_sys_ids = {}
    if not notification_ids:
        return servicenow_sys_ids

    retry_limit = _get_env_number("NOTIFICATION_JOB_GET_RETRY_LIMIT", NOTIFICATION_JOB_GET_RETRY_LIMIT, int, 1)
    retry_interval = _get_env_number("NOTIFICATION_JOB_GET_RETRY_INTERVAL", NOTIFICATION_JOB_GET_RETRY_INTERVAL, float, 0)

    organization_id = g.get('ORGANIZATION_ID')
    workspace_id = g.get('WORKSPACE_ID')
    host_name = os.environ.get('PLATFORM_API_HOST')
    port = os.environ.get('PLATFORM_API_PORT')
    header_para = {
        "User-Id": g.get('USER_ID'),
        "Language": g.get('LANGUAGE')
    }

    session = requests.Session()
    retries = Retry(total=5, backoff_factor=1)
    session.mount('http://', HTTPAdapter(max_retries=retries))
    session.mount('https://', HTTPAdapter(max_retries=retries))

    for destination_id, notification_id in notification_ids.items():
        api_url = f"http://{host_name}:{port}/internal-api/{organization_id}/platform/workspaces/{workspace_id}/notification-jobs/{notification_id}"

        # retry_limitは1回目の取得を含む合計試行回数(リトライ回数ではない)
        for count in range(1, retry_limit + 1):
            try:
                response = session.request(method='GET', url=api_url, timeout=2, headers=header_para)
            except requests.RequestException as e:
                g.applogger.warning(f"Failed to get notification job: notification_id={notification_id}, {e}")
                break

            if response.status_code != 200:
                g.applogger.warning(f"Failed to get notification job: notification_id={notification_id}, status_code={response.status_code}, body={response.text}")
                break

            notification_job = response.json().get("data") or {}

            # ServiceNow以外の通知先のジョブは対象外（送信完了を待つ必要もない）
            if notification_job.get("destination_kind") != "ServiceNow":
                break

            notification_status = notification_job.get("notification_status")
            if notification_status == "Unsent":
                if count < retry_limit:
                    g.applogger.debug(f"Notification job is unsent, retry({count}/{retry_limit}): notification_id={notification_id}")
                    time.sleep(retry_interval)
                    continue
                g.applogger.warning(f"Notification job is still unsent: notification_id={notification_id}")
                break

            if notification_status != "Successful":
                # 送信失敗(Failed)・有効期限切れ(AbortedExpired)
                g.applogger.warning(f"Notification job was not successful: notification_id={notification_id}, notification_status={notification_status}")
                break

            # ServiceNowのインシデント登録レスポンス: {"result": {"sys_id": "...", "number": "INC...", ...}}
            try:
                response_body = json.loads(notification_job.get("http_response_body") or "{}")
            except json.JSONDecodeError:
                g.applogger.warning(f"Invalid http_response_body format: notification_id={notification_id}")
                break

            result = response_body.get("result") if isinstance(response_body, dict) else None
            sys_id = result.get("sys_id") if isinstance(result, dict) else None
            if sys_id:
                servicenow_sys_ids[destination_id] = sys_id
            else:
                g.applogger.warning(f"sys_id not found in http_response_body: notification_id={notification_id}")
            break

    return servicenow_sys_ids


def send_action_notification(wsDb: DBConnectWs, event_list: list, decision_information: dict, result_type: str) -> dict:
    """
    アクションの事前/事後通知を同期送信し、ACTION_RESULTに格納する通知結果を返す

    NotificationProcessManager経由ではPFの通知APIの結果が受け取れないため、同期送信する
    OASE.sendは返り値に通知ジョブIDを含まないため、OASE.bulksendを使用する

    Args:
        wsDb (DBConnectWs): ワークスペースDB接続
        event_list (list): テンプレートに渡す通知データ(getBeforeActionEventList / getAfterActionEventList の戻り値)
        decision_information (dict): notification_type, rule_id
            省略可: _servicenow_sys_ids, _servicenow_notification_ids (予約変数。宛先ID(destination_id)をキーにした辞書。通知ジョブ登録APIのfunc_informationsに追加される)
        result_type (str): ACTION_RESULTに記録するtype("before_notification" / "after_notification")

    Returns:
        dict: {"type", "result", "msg", "notification_ids"}
            notification_ids (dict): {"<destination_id>": "<notification_id>"}
            送信失敗時も例外は発生させず、result=False（例外時はmsgに内容）を返す
    """
    try:
        notification_result = OASE.bulksend(wsDb, event_list, decision_information)
        g.applogger.debug(addline_msg('{}'.format(notification_result)))  # noqa: F405

        # success_notification_countは「テンプレート数 × 通知先数」の件数のため、1件以上成功かつ失敗0件で成功とする
        # 通知先・テンプレートが取得できなかった場合、OASE.bulksendは{}を返すため失敗扱いになる
        # failureはスレッド内で例外が発生したバッチの件数のため、これも0件であることを条件にする
        success = notification_result.get('success_notification_count', 0) > 0 \
            and notification_result.get('failure_notification_count', 0) == 0 \
            and notification_result.get('failure', 0) == 0

        # notificationsの要素は (イベントID, 通知先ID, 通知ジョブID) のタプル
        # 複数のServicenow宛先に対応するため、通知先ID(destination_id)をキーにした辞書にする
        notification_ids = {
            destination_id: notification_id
            for _, destination_id, notification_id in notification_result.get('notifications', [])
        }
        return {
            "type": result_type,
            "result": success,
            "msg": None,
            "notification_ids": notification_ids
        }

    except Exception as e:
        # 通知失敗でアクション処理全体を止めないよう、結果にFalseを記録して継続する
        g.applogger.warning(f"Failed {result_type} send: {decision_information}")
        g.applogger.warning(f"{e}")
        t = traceback.format_exc()
        g.applogger.warning("[timestamp={}] {}".format(str(get_iso_datetime()), arrange_stacktrace_format(t)))
        return {
            "type": result_type,
            "result": False,
            "msg": str(e),
            "notification_ids": {}
        }


def addline_msg(msg=''):
    """メッセージへの行追加(ダミー)

    本来はメッセージへの行追加処理だが、処理が重いためダミー化

    Args:
        msg (str, optional): メッセージ。デフォルトは''。

    Returns:
        str: メッセージ。
    """
    return msg

def InsertConclusionEvent(EventObj, RuleInfo, UseEventIdList, ConclusionLablesStr):
    # 結論イベント登録
    conclusionEvent = buildConclusionEvent(RuleInfo, UseEventIdList, ConclusionLablesStr)

    # MongoDBに結論イベント登録
    _id = EventObj.insert_event(conclusionEvent)

    tmp_msg = g.appmsg.get_log_message("BKY-90040", [_id])
    g.applogger.debug(tmp_msg)

    return True, conclusionEvent

def buildConclusionEvent(RuleInfo, UseEventIdList, ConclusionLablesStr):
    """
    結論イベントのデータを生成する（MongoDBへの登録は行わない）

    事前・事後通知でも結論イベントと同等のデータをテンプレートに渡すため、InsertConclusionEventと共通化している

    Args:
        RuleInfo (dict): ルール情報(RULE_ID, RULE_NAME, RULE_LABEL_NAME, TTL)
        UseEventIdList (list | str): 利用イベントIDのリスト、またはEVENT_ID_LIST(カンマ区切り文字列)
        ConclusionLablesStr (str): 結論イベントのラベル(CONCLUSION_EVENT_LABELS)のJSON文字列

    Returns:
        dict: 結論イベント
    """
    conclusionEvent = {}
    NowTime = int(datetime.datetime.now().timestamp())
    ConclusionLablesDict = json.loads(ConclusionLablesStr)

    conclusionEvent["labels"] = ConclusionLablesDict["labels"]
    conclusionEvent["labels"]["_exastro_event_collection_settings_id"] = ''
    conclusionEvent["labels"]["_exastro_fetched_time"] = NowTime
    conclusionEvent["labels"]["_exastro_end_time"] = NowTime + int(RuleInfo['TTL'])
    conclusionEvent["labels"]["_exastro_evaluated"] = "0"
    conclusionEvent["labels"]["_exastro_undetected"] = "0"
    conclusionEvent["labels"]["_exastro_timeout"] = "0"
    conclusionEvent["labels"]["_exastro_checked"] = "1"
    conclusionEvent["labels"]["_exastro_type"] = "conclusion"
    conclusionEvent["labels"]["_exastro_rule_name"] = RuleInfo['RULE_LABEL_NAME']
    conclusionEvent["exastro_created_at"] = datetime.datetime.now(datetime.timezone.utc)
    conclusionEvent["exastro_rules"] = []
    conclusionEvent["exastro_rules"].insert(0, {'id': RuleInfo['RULE_ID'], 'name': RuleInfo['RULE_NAME']})
    if type(UseEventIdList) == str:
        conclusionEvent["exastro_events"] = UseEventIdList.split(',')
    else:
        conclusionEvent["exastro_events"] = list(map(repr, UseEventIdList))
    conclusionEvent["exastro_label_key_inputs"] = ConclusionLablesDict["exastro_label_key_inputs"]

    return conclusionEvent

def getLabelGroup(wsDb):
    retDict = {}

    Rows = wsDb.table_select(oaseConst.V_OASE_LABEL_KEY_GROUP, 'WHERE DISUSE_FLAG = %s', [0])
    for Row in Rows:
        retDict[str(Row['LABEL_KEY_ID'])] = Row['LABEL_KEY_NAME']

    return retDict

def getIDtoLabelName(LabelMasterDict, uuid):
    uuid = str(uuid)
    if uuid not in LabelMasterDict:
        return False
    return LabelMasterDict[uuid]

def getRuleList(wsDb, sort_bv_priority=False):
    # 「ルール管理」からレコードを取得
    # ソート条件変更　ORDER BY AVAILABLE_FLAG DESC, RULE_PRIORITY ASC, FILTER_A ASC, FILTER_B DESC
    _ruleList = wsDb.table_select(oaseConst.T_OASE_RULE, 'WHERE DISUSE_FLAG = %s AND AVAILABLE_FLAG = %s ORDER BY AVAILABLE_FLAG DESC, RULE_PRIORITY ASC, FILTER_A ASC, FILTER_B DESC', [0, 1])
    if not _ruleList:
        msg = g.appmsg.get_log_message("BKY-90009", [oaseConst.T_OASE_RULE])
        return False, msg

    if sort_bv_priority is False:
        return True, _ruleList

    # 優先順位を正規化する
    # 優先順位を入力していない場合があるため、ソート順に並べて優先順位プロパティを更新しておく
    ruleList = []
    Priority = 1
    for rule_row in _ruleList:
        rule_row['RULE_PRIORITY'] = Priority
        Priority += 1
        ruleList.append(rule_row)
    return True, ruleList

def getFilterIDMap(wsDb):
    filterList = wsDb.table_select(oaseConst.T_OASE_FILTER, 'WHERE DISUSE_FLAG = %s AND AVAILABLE_FLAG = %s', [0, 1])
    if not filterList:
        # No records to process. Table: {}
        tmp_msg = g.appmsg.get_log_message("BKY-90009", [oaseConst.T_OASE_FILTER])
        g.applogger.debug(addline_msg('{}'.format(tmp_msg)))  # noqa: F405
        return False
    # Acquired filter management. Items: {}
    tmp_msg = g.appmsg.get_log_message("BKY-90010", [str(len(filterList))])
    g.applogger.debug(addline_msg('{}'.format(tmp_msg)))  # noqa: F405

    # key:value形式に変換して、フィルター設定をIDで引けるようにしておく
    filterIDMap = {}
    for filter in filterList:
        filterIDMap[filter["FILTER_ID"]] = filter

    return filterIDMap

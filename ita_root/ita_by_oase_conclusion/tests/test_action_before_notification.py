# Copyright 2026 NEC Corporation#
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

"""
Action.RegisterActionLog / process_before_action_notification のテスト

事前通知は、アクション(ACTION_ID)が設定されていなくても送信されることを確認する
(事前通知はアクション起動前に送信されるため、アクションの有無に依存しない)。
"""
import json

import pytest

import libs.action as la
from libs.action import Action
from libs.notification_data import Notification_data


class DummyEventObj:
    """ManageEventsのダミー実装(RegisterActionLogが使う最小限のメソッドのみ)"""

    def __init__(self, labels=None):
        self.labels = labels or {"host": "serverA"}

    def get_events(self, event_id):
        return True, {"labels": self.labels}

    def update_label_flag(self, event_id_list, update_flag_dict):
        return None


@pytest.fixture
def action(patch_global_g, patch_database_connections, patch_notification_and_writer):
    ws_db, _mock_mongo = patch_database_connections
    return Action(wsDb=ws_db, EventObj=DummyEventObj())


@pytest.fixture
def fake_before_notification(monkeypatch):
    """getBeforeActionEventList / send_action_notificationをモックし、呼び出し内容を記録する"""
    calls = {"get_before_action_event_list": [], "send_action_notification": []}

    def fake_get_before_action_event_list(self, UseEventIdList, action_log_entity, rule_entiry, action_entity):
        calls["get_before_action_event_list"].append(action_entity)
        return [{"events": [], "action": {}, "rule": {}}]

    def fake_send_action_notification(wsDb, event_list, decision_information, result_type):
        calls["send_action_notification"].append((event_list, decision_information, result_type))
        return {"type": result_type, "result": True, "msg": None, "notification_ids": {"dest1": "job001"}}

    monkeypatch.setattr(Notification_data, "getBeforeActionEventList", fake_get_before_action_event_list)
    monkeypatch.setattr(la, "send_action_notification", fake_send_action_notification)

    return calls


def _rule_info(**overrides):
    rule_info = {
        "RULE_ID": "rule001",
        "RULE_NAME": "Test Rule",
        "ACTION_ID": None,
        "ACTION_LABEL_INHERITANCE_FLAG": "0",
        "EVENT_LABEL_INHERITANCE_FLAG": "0",
        "CONCLUSION_LABEL_SETTINGS": [],
        "BEFORE_NOTIFICATION_DESTINATION": None,
        "TTL": 10,
    }
    rule_info.update(overrides)
    return rule_info


def test_before_notification_sent_without_action(action, fake_before_notification):
    """ACTION_IDが未設定でも、BEFORE_NOTIFICATION_DESTINATIONが設定されていれば事前通知が送信される"""
    rule_info = _rule_info(BEFORE_NOTIFICATION_DESTINATION="dest1")

    action_log_row = action.RegisterActionLog(rule_info, ["ev001"], {})

    # アクション情報なし(None)でgetBeforeActionEventListが呼ばれたことを確認
    assert fake_before_notification["get_before_action_event_list"] == [None]

    # 事前通知が送信されたことを確認
    assert len(fake_before_notification["send_action_notification"]) == 1
    _, decision_information, result_type = fake_before_notification["send_action_notification"][0]
    assert result_type == "before_notification"
    assert decision_information["rule_id"] == "rule001"

    # ACTION_RESULTにbefore_actionが記録されていることを確認
    action_result = json.loads(action_log_row["ACTION_RESULT"])
    assert action_result["before_action"]["result"] is True
    assert action_result["before_action"]["notification_ids"] == {"dest1": "job001"}


def test_before_notification_sent_with_action(action, fake_before_notification):
    """ACTION_IDが設定されている場合も、従来通り事前通知が送信される(アクション情報あり)"""
    ws_db = action.wsDb
    ws_db.table_data["T_OASE_ACTION"] = [{
        "ACTION_ID": "action001",
        "ACTION_NAME": "Test Action",
        "DISUSE_FLAG": 0,
    }]

    rule_info = _rule_info(ACTION_ID="action001", BEFORE_NOTIFICATION_DESTINATION="dest1")

    action.RegisterActionLog(rule_info, ["ev001"], {})

    # アクション情報あり(action_entity)でgetBeforeActionEventListが呼ばれたことを確認
    assert len(fake_before_notification["get_before_action_event_list"]) == 1
    action_entity = fake_before_notification["get_before_action_event_list"][0]
    assert action_entity is not None
    assert action_entity["ACTION_ID"] == "action001"

    assert len(fake_before_notification["send_action_notification"]) == 1


def test_before_notification_not_sent_without_destination(action, fake_before_notification):
    """BEFORE_NOTIFICATION_DESTINATIONが未設定の場合、事前通知は送信されない"""
    rule_info = _rule_info(BEFORE_NOTIFICATION_DESTINATION=None)

    action.RegisterActionLog(rule_info, ["ev001"], {})

    assert fake_before_notification["get_before_action_event_list"] == []
    assert fake_before_notification["send_action_notification"] == []

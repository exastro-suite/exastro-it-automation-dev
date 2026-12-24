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
libs.common_functions の send_action_notification / get_servicenow_sys_ids のテスト
"""
import json
import os

from unittest.mock import MagicMock

import libs.common_functions as cf
from libs.common_functions import get_servicenow_sys_ids, send_action_notification


class FakeOASE:
    """OASE.bulksendのダミー実装"""

    def __init__(self, return_value=None, exception=None):
        self.return_value = return_value or {}
        self.exception = exception
        self.calls = []

    def bulksend(self, wsDb, event_list, decision_information):
        self.calls.append((wsDb, event_list, decision_information))
        if self.exception:
            raise self.exception
        return self.return_value


class TestSendActionNotification:
    """send_action_notification のテストクラス"""

    def test_success(self, patch_global_g, monkeypatch):
        """成功件数>0かつ失敗0件の場合、result=Trueになることを確認"""
        fake_oase = FakeOASE(return_value={
            "success_notification_count": 2,
            "failure_notification_count": 0,
            "failure": 0,
            "notifications": [("ev1", "dest1", "job001")],
        })
        monkeypatch.setattr(cf, "OASE", fake_oase)

        result = send_action_notification(MagicMock(), [{"dummy": "event"}], {"rule_id": "r1"}, "before_notification")

        assert result["result"] is True
        assert result["type"] == "before_notification"
        assert result["notification_ids"] == {"dest1": "job001"}

    def test_thread_exception_counted_as_failure(self, patch_global_g, monkeypatch):
        """
        bulksend内でスレッド例外が発生した場合(failure_notification_countは増えないが
        failureカウントが増える)、resultがFalseになることを確認(回帰防止)
        """
        fake_oase = FakeOASE(return_value={
            # 一部バッチは成功しているため success_notification_count > 0 かつ
            # failure_notification_count == 0 だが、別バッチがスレッド例外で失敗(failure=1)している
            "success_notification_count": 2,
            "failure_notification_count": 0,
            "failure": 1,
            "notifications": [("ev1", "dest1", "job001")],
        })
        monkeypatch.setattr(cf, "OASE", fake_oase)

        result = send_action_notification(MagicMock(), [{"dummy": "event"}], {"rule_id": "r1"}, "after_notification")

        assert result["result"] is False

    def test_no_destination_or_template_is_failure(self, patch_global_g, monkeypatch):
        """通知先・テンプレートが取得できなかった場合(OASE.bulksendが{}を返す)は失敗扱いになることを確認"""
        fake_oase = FakeOASE(return_value={})
        monkeypatch.setattr(cf, "OASE", fake_oase)

        result = send_action_notification(MagicMock(), [{"dummy": "event"}], {"rule_id": "r1"}, "before_notification")

        assert result["result"] is False
        assert result["notification_ids"] == {}

    def test_exception_is_caught_and_returns_false(self, patch_global_g, monkeypatch):
        """OASE.bulksendが例外を発生させた場合、例外を外へ伝播させずresult=Falseを返すことを確認"""
        fake_oase = FakeOASE(exception=RuntimeError("boom"))
        monkeypatch.setattr(cf, "OASE", fake_oase)

        result = send_action_notification(MagicMock(), [{"dummy": "event"}], {"rule_id": "r1"}, "before_notification")

        assert result["result"] is False
        assert result["msg"] == "boom"
        assert result["notification_ids"] == {}


class TestGetServicenowSysIds:
    """get_servicenow_sys_ids のテストクラス"""

    def test_empty_notification_ids_returns_empty(self, patch_global_g):
        """notification_idsが空の場合、API呼び出しをせずに空辞書を返すことを確認"""
        assert get_servicenow_sys_ids({}) == {}

    def test_successful_servicenow_job_returns_sys_id(self, patch_global_g, mocker):
        """ServiceNow宛先でnotification_status=Successfulの場合、sys_idが取得できることを確認"""
        mocker.patch.dict(os.environ, {'PLATFORM_API_HOST': 'localhost', 'PLATFORM_API_PORT': '8080'})

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": {
            "destination_kind": "ServiceNow",
            "notification_status": "Successful",
            "http_response_body": json.dumps({"result": {"sys_id": "sys-abc123"}}),
        }}
        mocker.patch('requests.Session.request', return_value=mock_response)

        result = get_servicenow_sys_ids({"dest1": "job001"})

        assert result == {"dest1": "sys-abc123"}

    def test_non_servicenow_destination_is_excluded(self, patch_global_g, mocker):
        """ServiceNow以外の宛先のジョブは対象外になることを確認"""
        mocker.patch.dict(os.environ, {'PLATFORM_API_HOST': 'localhost', 'PLATFORM_API_PORT': '8080'})

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": {
            "destination_kind": "Email",
            "notification_status": "Successful",
        }}
        mock_request = mocker.patch('requests.Session.request', return_value=mock_response)

        result = get_servicenow_sys_ids({"dest1": "job001"})

        assert result == {}
        # 非ServiceNow宛先は1回確認した時点で対象外とするため、リトライはされない
        assert mock_request.call_count == 1

    def test_unsent_job_exhausts_retries_and_is_excluded(self, patch_global_g, mocker):
        """未送信(Unsent)のままリトライ上限に達した場合、対象外になることを確認"""
        mocker.patch.dict(os.environ, {
            'PLATFORM_API_HOST': 'localhost',
            'PLATFORM_API_PORT': '8080',
            'NOTIFICATION_JOB_GET_RETRY_LIMIT': '3',
            'NOTIFICATION_JOB_GET_RETRY_INTERVAL': '0',
        })

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": {
            "destination_kind": "ServiceNow",
            "notification_status": "Unsent",
        }}
        mock_request = mocker.patch('requests.Session.request', return_value=mock_response)

        result = get_servicenow_sys_ids({"dest1": "job001"})

        assert result == {}
        # リトライ上限(3回)まで取得を試みる
        assert mock_request.call_count == 3

    def test_failed_notification_status_is_excluded(self, patch_global_g, mocker):
        """送信失敗(Failed)の通知ジョブはsys_id取得対象外になることを確認"""
        mocker.patch.dict(os.environ, {'PLATFORM_API_HOST': 'localhost', 'PLATFORM_API_PORT': '8080'})

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": {
            "destination_kind": "ServiceNow",
            "notification_status": "Failed",
        }}
        mocker.patch('requests.Session.request', return_value=mock_response)

        result = get_servicenow_sys_ids({"dest1": "job001"})

        assert result == {}

    def test_multiple_destinations_only_servicenow_kept(self, patch_global_g, mocker):
        """複数宛先のうち、ServiceNowかつ送信成功のものだけが結果に残ることを確認"""
        mocker.patch.dict(os.environ, {'PLATFORM_API_HOST': 'localhost', 'PLATFORM_API_PORT': '8080'})

        responses_by_job = {
            "job-sn-ok": {
                "destination_kind": "ServiceNow",
                "notification_status": "Successful",
                "http_response_body": json.dumps({"result": {"sys_id": "sys-ok"}}),
            },
            "job-email": {
                "destination_kind": "Email",
                "notification_status": "Successful",
            },
        }

        def fake_request(method, url, timeout, headers):
            job_id = url.rsplit("/", 1)[-1]
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"data": responses_by_job[job_id]}
            return mock_response

        mocker.patch('requests.Session.request', side_effect=fake_request)

        result = get_servicenow_sys_ids({"dest_sn": "job-sn-ok", "dest_email": "job-email"})

        assert result == {"dest_sn": "sys-ok"}

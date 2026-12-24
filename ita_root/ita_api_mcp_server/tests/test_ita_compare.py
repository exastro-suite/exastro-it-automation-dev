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
"""
tools/ita_compare.py (compare-execute / compare-files) のユニットテスト

異常系では、g.applogger.info の呼び出し回数はチェックしない
(ログ出力を増減しただけでテストが壊れるのは望ましくないため)。
代わりに、送出される例外のメッセージに元のエラー内容が含まれているかどうかで検証する。
ダウンストリームAPI呼び出しは requests_mock で全てモック化する。
"""

import pytest

from libs import HTTPException
from tools import ita_compare

ORG_ID = "org1"
WS_ID = "ws1"
HOST = "ita-api-organization"
PORT = "8000"


@pytest.fixture(autouse=True)
def ita_env(monkeypatch):
    """ITA_API_ORAGANIZATION_HOST / PORT を固定値に設定する(呼び出しURLを決定的にするため)"""
    monkeypatch.setenv("ITA_API_ORAGANIZATION_HOST", HOST)
    monkeypatch.setenv("ITA_API_ORAGANIZATION_PORT", PORT)


class TestToolCompareExecute:
    """tool_compare_execute のテストクラス"""

    def test_missing_menu_raises(self, mock_flask_g):
        """異常系: menuが未指定の場合は例外が発生すること"""
        with pytest.raises(Exception, match="menu is required"):
            ita_compare.tool_compare_execute(
                {
                    "compare": "test_compare",
                    "base_date_1": "2026/01/01 00:00:00",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )

    def test_missing_compare_raises(self, mock_flask_g):
        """異常系: compareが未指定の場合は例外が発生すること"""
        with pytest.raises(Exception, match="compare is required"):
            ita_compare.tool_compare_execute(
                {
                    "menu": "compare_execute",
                    "base_date_1": "2026/01/01 00:00:00",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )

    def test_missing_base_date_1_raises(self, mock_flask_g):
        """異常系: base_date_1が未指定の場合は例外が発生すること"""
        with pytest.raises(Exception, match="base_date_1 is required"):
            ita_compare.tool_compare_execute(
                {
                    "menu": "compare_execute",
                    "compare": "test_compare",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )

    def test_missing_base_date_2_raises(self, mock_flask_g):
        """異常系: base_date_2が未指定の場合は例外が発生すること"""
        with pytest.raises(Exception, match="base_date_2 is required"):
            ita_compare.tool_compare_execute(
                {
                    "menu": "compare_execute",
                    "compare": "test_compare",
                    "base_date_1": "2026/01/01 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )

    def test_success_compare_execute_without_host(self, mock_flask_g, requests_mock):
        """正常系: 必須パラメータのみで比較実行が正常に行われること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/"
        arguments = {
            "menu": menu,
            "compare": "test_compare",
            "base_date_1": "2026/01/01 00:00:00",
            "base_date_2": "2026/01/02 00:00:00"
        }
        response_data = {
            "result": "success",
            "execution_id": "12345"
        }
        requests_mock.post(url, json=response_data, status_code=200)

        result = ita_compare.tool_compare_execute(
            arguments,
            {"organization_id": ORG_ID, "workspace_id": WS_ID}
        )

        assert result["result"] == response_data
        assert result["message"] == "Comparison execution started successfully."
        assert result["organization_id"] == ORG_ID
        assert result["workspace_id"] == WS_ID
        assert result["menu"] == menu

        # リクエストボディの検証
        request_body = requests_mock.last_request.json()
        assert request_body["compare"] == "test_compare"
        assert request_body["base_date_1"] == "2026/01/01 00:00:00"
        assert request_body["base_date_2"] == "2026/01/02 00:00:00"
        assert "host" not in request_body

    def test_success_compare_execute_with_host(self, mock_flask_g, requests_mock):
        """正常系: オプションパラメータhostを含めて比較実行が正常に行われること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/"
        arguments = {
            "menu": menu,
            "compare": "test_compare",
            "base_date_1": "2026/01/01 00:00:00",
            "base_date_2": "2026/01/02 00:00:00",
            "host": ["host1", "host2", "host3"]
        }
        response_data = {
            "result": "success",
            "execution_id": "12345"
        }
        requests_mock.post(url, json=response_data, status_code=200)

        result = ita_compare.tool_compare_execute(
            arguments,
            {"organization_id": ORG_ID, "workspace_id": WS_ID}
        )

        assert result["result"] == response_data
        assert result["message"] == "Comparison execution started successfully."
        assert result["organization_id"] == ORG_ID
        assert result["workspace_id"] == WS_ID
        assert result["menu"] == menu

        # リクエストボディの検証
        request_body = requests_mock.last_request.json()
        assert request_body["compare"] == "test_compare"
        assert request_body["base_date_1"] == "2026/01/01 00:00:00"
        assert request_body["base_date_2"] == "2026/01/02 00:00:00"
        assert request_body["host"] == ["host1", "host2", "host3"]

    def test_success_compare_execute_with_empty_host(self, mock_flask_g, requests_mock):
        """正常系: 空のhostリストを指定した場合、リクエストボディにhostが含まれないこと"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/"
        arguments = {
            "menu": menu,
            "compare": "test_compare",
            "base_date_1": "2026/01/01 00:00:00",
            "base_date_2": "2026/01/02 00:00:00",
            "host": []
        }
        response_data = {
            "result": "success",
            "execution_id": "12345"
        }
        requests_mock.post(url, json=response_data, status_code=200)

        result = ita_compare.tool_compare_execute(
            arguments,
            {"organization_id": ORG_ID, "workspace_id": WS_ID}
        )

        assert result["result"] == response_data

        # リクエストボディの検証（空のhostは含まれない）
        request_body = requests_mock.last_request.json()
        assert "host" not in request_body

    def test_http_failure_raises_httpexception(self, mock_flask_g, requests_mock):
        """異常系: ダウンストリームAPIが200以外を返した場合、HTTPExceptionが発生すること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/"
        requests_mock.post(url, json={"message": "error", "result": "NG"}, status_code=500)

        with pytest.raises(HTTPException) as exc_info:
            ita_compare.tool_compare_execute(
                {
                    "menu": menu,
                    "compare": "test_compare",
                    "base_date_1": "2026/01/01 00:00:00",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )
        assert exc_info.value.tool_name == "compare-execute"

    def test_http_400_raises_httpexception(self, mock_flask_g, requests_mock):
        """異常系: ダウンストリームAPIが400を返した場合、HTTPExceptionが発生すること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/"
        requests_mock.post(url, json={"message": "Bad Request"}, status_code=400)

        with pytest.raises(HTTPException) as exc_info:
            ita_compare.tool_compare_execute(
                {
                    "menu": menu,
                    "compare": "test_compare",
                    "base_date_1": "2026/01/01 00:00:00",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )
        assert exc_info.value.tool_name == "compare-execute"


class TestToolCompareFiles:
    """tool_compare_files のテストクラス"""

    def test_missing_menu_raises(self, mock_flask_g):
        """異常系: menuが未指定の場合は例外が発生すること"""
        with pytest.raises(Exception, match="menu is required"):
            ita_compare.tool_compare_files(
                {
                    "compare": "test_compare",
                    "base_date_1": "2026/01/01 00:00:00",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )

    def test_missing_compare_raises(self, mock_flask_g):
        """異常系: compareが未指定の場合は例外が発生すること"""
        with pytest.raises(Exception, match="compare is required"):
            ita_compare.tool_compare_files(
                {
                    "menu": "compare_execute",
                    "base_date_1": "2026/01/01 00:00:00",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )

    def test_missing_base_date_1_raises(self, mock_flask_g):
        """異常系: base_date_1が未指定の場合は例外が発生すること"""
        with pytest.raises(Exception, match="base_date_1 is required"):
            ita_compare.tool_compare_files(
                {
                    "menu": "compare_execute",
                    "compare": "test_compare",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )

    def test_missing_base_date_2_raises(self, mock_flask_g):
        """異常系: base_date_2が未指定の場合は例外が発生すること"""
        with pytest.raises(Exception, match="base_date_2 is required"):
            ita_compare.tool_compare_files(
                {
                    "menu": "compare_execute",
                    "compare": "test_compare",
                    "base_date_1": "2026/01/01 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )

    def test_success_compare_files_without_optional_params(self, mock_flask_g, requests_mock):
        """正常系: 必須パラメータのみでファイル比較実行が正常に行われること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/file/"
        arguments = {
            "menu": menu,
            "compare": "test_compare",
            "base_date_1": "2026/01/01 00:00:00",
            "base_date_2": "2026/01/02 00:00:00"
        }
        response_data = {
            "result": "success",
            "execution_id": "12345"
        }
        requests_mock.post(url, json=response_data, status_code=200)

        result = ita_compare.tool_compare_files(
            arguments,
            {"organization_id": ORG_ID, "workspace_id": WS_ID}
        )

        assert result["result"] == response_data
        assert result["message"] == "File comparison execution started successfully."
        assert result["organization_id"] == ORG_ID
        assert result["workspace_id"] == WS_ID
        assert result["menu"] == menu

        # リクエストボディの検証
        request_body = requests_mock.last_request.json()
        assert request_body["compare"] == "test_compare"
        assert request_body["base_date_1"] == "2026/01/01 00:00:00"
        assert request_body["base_date_2"] == "2026/01/02 00:00:00"
        assert "host" not in request_body
        assert "copmare_target_column" not in request_body

    def test_success_compare_files_with_host(self, mock_flask_g, requests_mock):
        """正常系: オプションパラメータhostを含めてファイル比較実行が正常に行われること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/file/"
        arguments = {
            "menu": menu,
            "compare": "test_compare",
            "base_date_1": "2026/01/01 00:00:00",
            "base_date_2": "2026/01/02 00:00:00",
            "host": "test_host"
        }
        response_data = {
            "result": "success",
            "execution_id": "12345"
        }
        requests_mock.post(url, json=response_data, status_code=200)

        result = ita_compare.tool_compare_files(
            arguments,
            {"organization_id": ORG_ID, "workspace_id": WS_ID}
        )

        assert result["result"] == response_data
        assert result["message"] == "File comparison execution started successfully."

        # リクエストボディの検証
        request_body = requests_mock.last_request.json()
        assert request_body["host"] == "test_host"

    def test_success_compare_files_with_compare_target_column(self, mock_flask_g, requests_mock):
        """正常系: オプションパラメータcompare_target_columnを含めてファイル比較実行が正常に行われること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/file/"
        arguments = {
            "menu": menu,
            "compare": "test_compare",
            "base_date_1": "2026/01/01 00:00:00",
            "base_date_2": "2026/01/02 00:00:00",
            "compare_target_column": "test_column"
        }
        response_data = {
            "result": "success",
            "execution_id": "12345"
        }
        requests_mock.post(url, json=response_data, status_code=200)

        result = ita_compare.tool_compare_files(
            arguments,
            {"organization_id": ORG_ID, "workspace_id": WS_ID}
        )

        assert result["result"] == response_data
        assert result["message"] == "File comparison execution started successfully."

        # リクエストボディの検証（typoに注意: copmare_target_column）
        request_body = requests_mock.last_request.json()
        assert request_body["copmare_target_column"] == "test_column"

    def test_success_compare_files_with_all_optional_params(self, mock_flask_g, requests_mock):
        """正常系: 全てのオプションパラメータを含めてファイル比較実行が正常に行われること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/file/"
        arguments = {
            "menu": menu,
            "compare": "test_compare",
            "base_date_1": "2026/01/01 00:00:00",
            "base_date_2": "2026/01/02 00:00:00",
            "host": "test_host",
            "compare_target_column": "test_column"
        }
        response_data = {
            "result": "success",
            "execution_id": "12345"
        }
        requests_mock.post(url, json=response_data, status_code=200)

        result = ita_compare.tool_compare_files(
            arguments,
            {"organization_id": ORG_ID, "workspace_id": WS_ID}
        )

        assert result["result"] == response_data
        assert result["message"] == "File comparison execution started successfully."
        assert result["organization_id"] == ORG_ID
        assert result["workspace_id"] == WS_ID
        assert result["menu"] == menu

        # リクエストボディの検証
        request_body = requests_mock.last_request.json()
        assert request_body["compare"] == "test_compare"
        assert request_body["base_date_1"] == "2026/01/01 00:00:00"
        assert request_body["base_date_2"] == "2026/01/02 00:00:00"
        assert request_body["host"] == "test_host"
        assert request_body["copmare_target_column"] == "test_column"

    def test_success_compare_files_with_empty_host(self, mock_flask_g, requests_mock):
        """正常系: 空のhostを指定した場合、リクエストボディにhostが含まれないこと"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/file/"
        arguments = {
            "menu": menu,
            "compare": "test_compare",
            "base_date_1": "2026/01/01 00:00:00",
            "base_date_2": "2026/01/02 00:00:00",
            "host": ""
        }
        response_data = {
            "result": "success",
            "execution_id": "12345"
        }
        requests_mock.post(url, json=response_data, status_code=200)

        result = ita_compare.tool_compare_files(
            arguments,
            {"organization_id": ORG_ID, "workspace_id": WS_ID}
        )

        assert result["result"] == response_data

        # リクエストボディの検証（空のhostは含まれない）
        request_body = requests_mock.last_request.json()
        assert "host" not in request_body

    def test_http_failure_raises_httpexception(self, mock_flask_g, requests_mock):
        """異常系: ダウンストリームAPIが200以外を返した場合、HTTPExceptionが発生すること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/file/"
        requests_mock.post(url, json={"message": "error", "result": "NG"}, status_code=500)

        with pytest.raises(HTTPException) as exc_info:
            ita_compare.tool_compare_files(
                {
                    "menu": menu,
                    "compare": "test_compare",
                    "base_date_1": "2026/01/01 00:00:00",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )
        assert exc_info.value.tool_name == "compare-files"

    def test_http_404_raises_httpexception(self, mock_flask_g, requests_mock):
        """異常系: ダウンストリームAPIが404を返した場合、HTTPExceptionが発生すること"""
        menu = "compare_execute"
        url = f"http://{HOST}:{PORT}/api/{ORG_ID}/workspaces/{WS_ID}/ita/menu/{menu}/compare/execute/file/"
        requests_mock.post(url, json={"message": "Not Found"}, status_code=404)

        with pytest.raises(HTTPException) as exc_info:
            ita_compare.tool_compare_files(
                {
                    "menu": menu,
                    "compare": "test_compare",
                    "base_date_1": "2026/01/01 00:00:00",
                    "base_date_2": "2026/01/02 00:00:00"
                },
                {"organization_id": ORG_ID, "workspace_id": WS_ID}
            )
        assert exc_info.value.tool_name == "compare-files"

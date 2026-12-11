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
menu_filter_controller の get_filter / post_filter のページ指定のテスト

DB・権限チェックはモックし、レスポンスの形(api_filter を通した結果)を検証する。
  - ページ指定なし: 従来と同じ(dataはレコードのリスト、pagerなし)
  - ページ指定あり: dataは同じくレコードのリストで、トップレベルにpagerが付く
  - 不正なページ指定: 499-00201 のエラーレスポンス
"""

import pytest
from unittest.mock import MagicMock, patch
from flask import Flask, g

from controllers import menu_filter_controller as ctrl

RECORDS = [{'parameter': {'a': 1}, 'file': {}}, {'parameter': {'a': 2}, 'file': {}}]


@pytest.fixture
def env():
    # セッション共有のFlaskコンテキスト(app_context_with_mock_g)は使わず、テストごとに独立したアプリを使う
    app = Flask(__name__)

    def _rest_filter(objdbca, menu, filter_parameter, base64_file_flg=True, pager=None):
        if pager is not None and pager.get('with_total'):
            pager['total_count'] = 25
        return list(RECORDS)

    with patch.object(ctrl, 'DBConnectWs', return_value=MagicMock()), \
            patch.object(ctrl, 'check_menu_info'), \
            patch.object(ctrl, 'check_sheet_type'), \
            patch.object(ctrl, 'check_auth_menu'), \
            patch.object(ctrl.menu_filter, 'rest_filter', side_effect=_rest_filter) as rest_filter, \
            app.test_request_context('/api/org1/workspaces/ws1/ita/menu/m/filter/', method='POST', json={}):
        g.applogger = MagicMock()
        g.appmsg = MagicMock()
        g.appmsg.get_api_message.return_value = "pager error"
        g.appmsg.get_log_message.return_value = "pager error"
        yield rest_filter


CALLS = {
    'get': lambda **kw: ctrl.get_filter('org1', 'ws1', 'm', **kw),
    'post': lambda **kw: ctrl.post_filter('org1', 'ws1', 'm', **kw),
}


@pytest.mark.parametrize('method', ['get', 'post'])
def test_without_pager_response_is_unchanged(env, method):
    body, status = CALLS[method]()
    assert status == 200
    assert body['data'] == RECORDS
    assert 'pager' not in body
    assert env.call_args.kwargs['pager'] is None


@pytest.mark.parametrize('method', ['get', 'post'])
def test_with_pager_data_stays_list_and_pager_is_top_level(env, method):
    body, status = CALLS[method](page=2, per_page=10)
    assert status == 200
    assert body['data'] == RECORDS
    assert isinstance(body['data'], list)
    # with_total 未指定の場合は数えないため、total_count / total_pages は None
    assert body['pager'] == {'page': 2, 'per_page': 10, 'total_count': None, 'total_pages': None}


@pytest.mark.parametrize('method', ['get', 'post'])
def test_with_total_returns_total_count(env, method):
    body, status = CALLS[method](page=2, per_page=10, with_total=True)
    assert status == 200
    assert body['data'] == RECORDS
    assert body['pager'] == {'page': 2, 'per_page': 10, 'total_count': 25, 'total_pages': 3}


@pytest.mark.parametrize('method', ['get', 'post'])
def test_with_total_alone_is_ignored(env, method):
    body, status = CALLS[method](with_total=True)
    assert status == 200
    assert 'pager' not in body
    assert env.call_args.kwargs['pager'] is None


@pytest.mark.parametrize('method', ['get', 'post'])
def test_only_per_page_defaults_page_to_1(env, method):
    body, _ = CALLS[method](per_page=5, with_total=True)
    assert body['pager'] == {'page': 1, 'per_page': 5, 'total_count': 25, 'total_pages': 5}


@pytest.mark.parametrize('method', ['get', 'post'])
def test_invalid_pager_returns_error_response(env, method):
    body, status = CALLS[method](page=0, per_page=10)
    assert status == 499
    assert body['result'] == '499-00201'
    assert 'data' not in body
    assert 'pager' not in body
    env.assert_not_called()

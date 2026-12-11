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
common_libs.api.make_response の pager 引数のテスト

- pager 未指定(既定)の場合は、従来と同じレスポンスであること(他のAPIへの影響がないこと)
- pager 指定時は、成功時のレスポンスのトップレベルに "pager" が追加され、"data" は変わらないこと
- エラー時のレスポンスには "pager" を付けないこと
"""

import pytest
from unittest.mock import MagicMock
from flask import Flask, g

from common_libs.api import util as api_util

PAGER = {'page': 2, 'per_page': 10, 'total_count': 25, 'total_pages': 3}


@pytest.fixture
def req_ctx():
    # セッション共有のFlaskコンテキスト(app_context_with_mock_g)は使わず、テストごとに独立したアプリを使う
    # (共有コンテキストにg.applogger等を残すと、Flaskコンテキストなしを前提とする他のテストに影響するため)
    app = Flask(__name__)
    with app.test_request_context('/api/org1/workspaces/ws1/ita/menu/m/filter/'):
        g.applogger = MagicMock()
        yield


def test_without_pager_is_unchanged(req_ctx):
    body, status = api_util.make_response([{'a': 1}])
    assert status == 200
    assert body['data'] == [{'a': 1}]
    assert 'pager' not in body
    assert set(body.keys()) == {'result', 'message', 'ts', 'data'}


def test_with_pager_adds_top_level_pager_and_keeps_data(req_ctx):
    body, status = api_util.make_response([{'a': 1}], "", "000-00000", 200, None, PAGER)
    assert status == 200
    assert body['data'] == [{'a': 1}]
    assert body['pager'] == PAGER


def test_pager_keyword_argument(req_ctx):
    body, _ = api_util.make_response(data=[], pager=PAGER)
    assert body['data'] == []
    assert body['pager'] == PAGER


def test_error_response_has_no_pager(req_ctx):
    body, status = api_util.make_response(None, "error message", "499-00001", 499, None, PAGER)
    assert status == 499
    assert 'data' not in body
    assert 'pager' not in body

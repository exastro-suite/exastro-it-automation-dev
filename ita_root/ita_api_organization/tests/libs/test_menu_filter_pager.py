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
メニューフィルターAPIのページャー機能のテスト

- make_pager(): page / per_page の検証とデフォルト値
- make_pager_info(): ページ指定時にレスポンスのトップレベルへ付けるページ情報の生成
- rest_filter(): ページ指定の有無にかかわらず、常にレコードのリストを返す(ページ情報は pager の辞書に設定する)
"""

import pytest
from unittest.mock import MagicMock, patch
from flask import g

from libs import menu_filter
from libs.menu_filter import make_pager, make_pager_info, PAGER_DEFAULT_PER_PAGE, PAGER_MAX_PER_PAGE, PAGER_MAX_PAGE
from common_libs.common.exception import AppException


@pytest.fixture
def mock_g(app_context_with_mock_g):
    g.appmsg.get_api_message.return_value = "pager error"
    yield


class TestMakePager:
    def test_not_specified_returns_none(self, mock_g):
        assert make_pager() is None
        assert make_pager(None, None) is None

    def test_default_values(self, mock_g):
        assert make_pager(page=3) == {'page': 3, 'per_page': PAGER_DEFAULT_PER_PAGE, 'with_total': False}
        assert make_pager(per_page=50) == {'page': 1, 'per_page': 50, 'with_total': False}

    def test_string_values_are_converted(self, mock_g):
        assert make_pager('2', '10') == {'page': 2, 'per_page': 10, 'with_total': False}
        assert make_pager(2.0, 10.0) == {'page': 2, 'per_page': 10, 'with_total': False}

    def test_boundary_values(self, mock_g):
        assert make_pager(1, 1) == {'page': 1, 'per_page': 1, 'with_total': False}
        assert make_pager(PAGER_MAX_PAGE, 1) == {'page': PAGER_MAX_PAGE, 'per_page': 1, 'with_total': False}
        assert make_pager(1, PAGER_MAX_PER_PAGE) == {'page': 1, 'per_page': PAGER_MAX_PER_PAGE, 'with_total': False}

    def test_with_total(self, mock_g):
        assert make_pager(2, 10, True)['with_total'] is True
        assert make_pager(2, 10, False)['with_total'] is False
        assert make_pager(2, 10, None)['with_total'] is False
        # True 以外(文字列など)は「数える」指定として扱わない
        assert make_pager(2, 10, 'true')['with_total'] is False

    def test_with_total_alone_is_ignored(self, mock_g):
        # page / per_page が未指定の場合は、with_total だけではページ取得にならない(従来どおり全件取得)
        assert make_pager(with_total=True) is None

    @pytest.mark.parametrize('page, per_page', [
        (0, 10), (-1, 10), ('a', 10), (PAGER_MAX_PAGE + 1, 10), (99999999999999999, 1000),
        (1.9, 10), (1, 2.5), (True, 10), (1, True),
        (1, 0), (1, -5), (1, 'x'), (1, PAGER_MAX_PER_PAGE + 1),
    ])
    def test_invalid_values_raise(self, mock_g, page, per_page):
        with pytest.raises(AppException) as e:
            make_pager(page, per_page)
        assert e.value.args[0] == '499-00201'


class TestMakePagerInfo:
    @pytest.mark.parametrize('total, per_page, pages', [
        (0, 10, 0), (1, 10, 1), (10, 10, 1), (11, 10, 2), (25, 10, 3),
    ])
    def test_total_pages(self, total, per_page, pages):
        pager = {'page': 1, 'per_page': per_page, 'total_count': total}
        assert make_pager_info(pager) == {'page': 1, 'per_page': per_page, 'total_count': total, 'total_pages': pages}

    def test_without_total_count_returns_none(self):
        # with_total が指定されず、全件数を数えていない場合は、total_count / total_pages は None
        pager = {'page': 2, 'per_page': 10, 'with_total': False}
        assert make_pager_info(pager) == {'page': 2, 'per_page': 10, 'total_count': None, 'total_pages': None}


class TestRestFilterPager:
    def _patch_table(self, sheet_type='1', records=None, total=25):
        objmenu = MagicMock()
        objmenu.get_objtable.return_value = True
        objmenu.get_sheet_type.return_value = sheet_type

        def _rest_filter(param, mode, base64_file_flg=True, pager=None):
            if pager is not None and pager.get('with_total'):
                pager['total_count'] = total
            return '000-00000', records if records is not None else [], ''
        objmenu.rest_filter.side_effect = _rest_filter
        return objmenu

    def test_without_pager_returns_list(self, mock_g):
        objmenu = self._patch_table(records=[{'parameter': {'a': 1}}])
        with patch('libs.menu_filter.load_table.loadTable', return_value=objmenu):
            res = menu_filter.rest_filter(MagicMock(), 'menu', {})
        assert res == [{'parameter': {'a': 1}}]

    def test_with_pager_still_returns_list_and_sets_total_count(self, mock_g):
        # ページ指定時も戻り値はレコードのリストのまま(型が変わらない)。全件数は pager の辞書に設定される
        objmenu = self._patch_table(records=[{'parameter': {'a': 1}}], total=25)
        pager = make_pager(2, 10, True)
        with patch('libs.menu_filter.load_table.loadTable', return_value=objmenu):
            res = menu_filter.rest_filter(MagicMock(), 'menu', {}, pager=pager)
        assert res == [{'parameter': {'a': 1}}]
        assert make_pager_info(pager) == {'page': 2, 'per_page': 10, 'total_count': 25, 'total_pages': 3}

    def test_with_pager_without_with_total_does_not_count(self, mock_g):
        objmenu = self._patch_table(records=[{'parameter': {'a': 1}}], total=25)
        pager = make_pager(2, 10)
        with patch('libs.menu_filter.load_table.loadTable', return_value=objmenu):
            res = menu_filter.rest_filter(MagicMock(), 'menu', {}, pager=pager)
        assert res == [{'parameter': {'a': 1}}]
        assert make_pager_info(pager) == {'page': 2, 'per_page': 10, 'total_count': None, 'total_pages': None}

    def test_mongo_sheet_type_passes_pager(self, mock_g):
        objmenu = self._patch_table(sheet_type='26')
        pager = make_pager(1, 5, True)
        mock_collection = MagicMock()

        def _coll_filter(param, mode, objdbca, pager=None):
            pager['total_count'] = 7
            return '000-00000', [{'parameter': {'b': 2}}], ''
        mock_collection.rest_filter.side_effect = _coll_filter
        with patch('libs.menu_filter.load_table.loadTable', return_value=objmenu), \
                patch('libs.menu_filter.MONGOConnectWs', return_value=MagicMock()), \
                patch('libs.menu_filter.loadCollection', return_value=mock_collection):
            res = menu_filter.rest_filter(MagicMock(), 'menu', {}, pager=pager)
        assert res == [{'parameter': {'b': 2}}]
        info = make_pager_info(pager)
        assert info['total_count'] == 7
        assert info['total_pages'] == 2


class TestSwaggerPagerValidation:
    """swaggerのminimum / maximumにより、不正なpage / per_pageがAPI層で400になること"""

    @pytest.fixture
    def client(self, app_context_with_mock_g):
        import os
        import connexion
        root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        app = connexion.FlaskApp(__name__, specification_dir=f'{root}/swagger/')
        app.add_api('swagger.yaml', validate_responses=False)
        return app.app.test_client()

    @pytest.mark.parametrize('query', [
        'page=0', 'page=abc', 'page=1000001', 'per_page=0', 'per_page=1001', 'per_page=abc', 'with_total=abc',
    ])
    @pytest.mark.parametrize('method', ['get', 'post'])
    def test_invalid_value_is_rejected_with_400(self, client, method, query):
        url = '/api/org1/workspaces/ws1/ita/menu/m/filter/?' + query
        kwargs = {'json': {}} if method == 'post' else {}
        res = getattr(client, method)(url, **kwargs)
        assert res.status_code == 400

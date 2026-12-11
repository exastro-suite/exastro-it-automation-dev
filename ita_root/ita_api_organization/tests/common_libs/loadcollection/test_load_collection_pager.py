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
loadCollection.rest_filter() のページャー指定時のテスト(MongoDB: シートタイプ26)

- pager未指定の場合は従来どおり(sort/skip/limitなし)であること
- pager指定時に、件数取得と _id での sort・skip・limit が行われること
- mode='mongo' 以外ではpagerが無視されること
"""

import pytest
from unittest.mock import MagicMock

from common_libs.loadcollection.load_collection import loadCollection


@pytest.fixture
def env():
    """MongoDBのコレクション・カーソルをモックした loadCollection を生成する"""
    cursor = MagicMock(name='cursor')
    cursor.sort.return_value = cursor
    cursor.skip.return_value = cursor
    cursor.limit.return_value = cursor

    mongo_collection = MagicMock(name='mongo_collection')
    mongo_collection.find.return_value = cursor
    mongo_collection.count_documents.return_value = 42

    collection_obj = MagicMock(name='collection_obj')
    collection_obj.create_where.return_value = {'k': 'v'}
    collection_obj.create_result.return_value = [{'parameter': {}}]

    wsMongo = MagicMock(name='wsMongo')
    wsMongo.get_collection_name.return_value = 'coll'
    wsMongo.create_collection.return_value = collection_obj
    wsMongo.collection.return_value = mongo_collection

    load_table = MagicMock(name='load_table')
    load_table.get_table_name.return_value = 'T_OASE_EVENT'

    return loadCollection(wsMongo, load_table), mongo_collection, cursor, collection_obj


def test_without_pager_is_unchanged(env):
    obj, mongo_collection, cursor, collection_obj = env

    status_code, result, msg = obj.rest_filter({}, 'mongo', MagicMock())

    assert status_code == '000-00000'
    mongo_collection.find.assert_called_once_with(filter={'k': 'v'})
    cursor.sort.assert_not_called()
    cursor.skip.assert_not_called()
    cursor.limit.assert_not_called()
    mongo_collection.count_documents.assert_not_called()
    # 整形処理には find() のカーソルがそのまま渡されること
    assert collection_obj.create_result.call_args.args[0] is mongo_collection.find.return_value


def test_pager_without_with_total_does_not_count(env):
    obj, mongo_collection, cursor, collection_obj = env
    pager = {'page': 3, 'per_page': 10, 'with_total': False}

    obj.rest_filter({}, 'mongo', MagicMock(), pager=pager)

    mongo_collection.count_documents.assert_not_called()
    assert 'total_count' not in pager
    cursor.sort.assert_called_once_with('_id', 1)
    cursor.skip.assert_called_once_with(20)
    cursor.limit.assert_called_once_with(10)


def test_pager_applies_sort_skip_limit_and_total_count(env):
    obj, mongo_collection, cursor, collection_obj = env
    pager = {'page': 3, 'per_page': 10, 'with_total': True}

    status_code, result, msg = obj.rest_filter({}, 'mongo', MagicMock(), pager=pager)

    assert pager['total_count'] == 42
    mongo_collection.count_documents.assert_called_once_with({'k': 'v'})
    mongo_collection.find.assert_called_once_with(filter={'k': 'v'})
    cursor.sort.assert_called_once_with('_id', 1)
    cursor.skip.assert_called_once_with(20)
    cursor.limit.assert_called_once_with(10)
    # 絞り込み済みのカーソルが整形処理に渡されること
    assert collection_obj.create_result.call_args.args[0] is cursor
    assert result == [{'parameter': {}}]


def test_pager_first_page_skip_is_zero(env):
    obj, mongo_collection, cursor, collection_obj = env

    obj.rest_filter({}, 'mongo', MagicMock(), pager={'page': 1, 'per_page': 5})

    cursor.skip.assert_called_once_with(0)
    cursor.limit.assert_called_once_with(5)


def test_pager_is_ignored_for_count_mode(env):
    obj, mongo_collection, cursor, collection_obj = env
    pager = {'page': 2, 'per_page': 5}

    status_code, result, msg = obj.rest_filter({}, 'mongo_count', MagicMock(), pager=pager)

    assert result == 42
    cursor.skip.assert_not_called()
    assert 'total_count' not in pager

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
Ansible-Pioneer向けドキュメント(documents/{ja,en}/menu-reference/pioneer_scenario_building.md)
のテスト。考え方・検証内容はtest_documents_oase.pyと同じ(そちらのdocstring参照)。

Tests for the Ansible-Pioneer document
(documents/{ja,en}/menu-reference/pioneer_scenario_building.md).
See test_documents_oase.py's docstring for the rationale; this mirrors it.
"""
import json
import re
from pathlib import Path

import pytest

from tools import search_documents

DOCUMENTS_ROOT = Path(__file__).resolve().parent.parent / "documents"
LANGUAGES = ("ja", "en")

PIONEER_DOCUMENTS = (
    "menu-reference/pioneer_scenario_building.md",
    "tool-reference/maintenance-all.md",
    "tool-reference/driver-control.md",
)

REFERENCE_PATTERN = re.compile(r"`((?:[A-Za-z0-9_\-]+/)+[A-Za-z0-9_\-]+\.md)`")
JSON_BLOCK_PATTERN = re.compile(r"```json\n(.*?)```", re.S)
SECTION_PATTERN = re.compile(r"^(#{1,6}) ", re.M)


def _read(lang, source):
    return (DOCUMENTS_ROOT / lang / source).read_text(encoding="utf-8")


def _json_blocks(text):
    return JSON_BLOCK_PATTERN.findall(text)


def _parse_json_example(block):
    """test_documents_oase.pyの_parse_json_exampleと同じ(JSONの3つの書き方に対応)。"""
    lines = [line for line in block.splitlines() if not line.strip().startswith("//")]
    body = "\n".join(lines).strip()
    if not body:
        return []
    try:
        return [json.loads(body)]
    except json.JSONDecodeError as e:
        first_error = e
    try:
        return [json.loads("{" + body + "}")]
    except json.JSONDecodeError:
        pass
    try:
        return [json.loads(line) for line in lines if line.strip()]
    except json.JSONDecodeError:
        raise first_error


def _cases():
    return [(lang, source) for lang in LANGUAGES for source in PIONEER_DOCUMENTS]


def _case_id(case):
    return "{}:{}".format(*case)


@pytest.fixture
def document_path(monkeypatch):
    """get-document の検索対象をリポジトリ内の documents/<言語> に差し替える"""
    def _set(lang):
        monkeypatch.setattr(search_documents, "DOCUMENT_PATH", str(DOCUMENTS_ROOT / lang))
    return _set


class TestPioneerDocumentsExist:
    @pytest.mark.parametrize("case", _cases(), ids=_case_id)
    def test_document_exists_and_has_title(self, case):
        lang, source = case
        path = DOCUMENTS_ROOT / lang / source
        assert path.is_file(), "missing: {}".format(path)
        first_line = path.read_text(encoding="utf-8").splitlines()[0]
        assert first_line.startswith("# ")

    def test_same_file_set_in_both_languages(self):
        ja = {p.name for p in (DOCUMENTS_ROOT / "ja" / "menu-reference").glob("pioneer_*.md")}
        en = {p.name for p in (DOCUMENTS_ROOT / "en" / "menu-reference").glob("pioneer_*.md")}
        assert ja == en, "only ja={} only en={}".format(sorted(ja - en), sorted(en - ja))


class TestGetDocument:
    @pytest.mark.parametrize("case", _cases(), ids=_case_id)
    def test_get_document_returns_full_text(self, mock_flask_g, document_path, case):
        lang, source = case
        document_path(lang)

        result = search_documents.tool_get_document({"source": source}, {"user_id": "u1"})

        assert result["text"] == _read(lang, source)
        assert result["filename"] == Path(source).name
        assert result["directory"] == str(Path(source).parent)
        assert result["title"]
        assert result["message"] == "Document retrieved successfully."


class TestReferencedDocuments:
    @pytest.mark.parametrize("case", _cases(), ids=_case_id)
    def test_referenced_paths_resolve_with_get_document(self, mock_flask_g, document_path, case):
        # pioneer_scenario_building.mdがget-documentの取得先として案内しているパス
        # (ansible_pioneer.md, driver-control.md等)が、実際に解決できること
        lang, source = case
        document_path(lang)
        references = sorted(set(REFERENCE_PATTERN.findall(_read(lang, source))))

        unresolved = []
        for reference in references:
            try:
                search_documents._resolve_document_source(reference)
            except (ValueError, FileNotFoundError):
                unresolved.append(reference)

        assert unresolved == [], "{} references missing documents: {}".format(source, unresolved)


class TestJsonExamples:
    @pytest.mark.parametrize("case", _cases(), ids=_case_id)
    def test_json_examples_are_valid_json(self, case):
        lang, source = case
        broken = []
        for index, block in enumerate(_json_blocks(_read(lang, source))):
            try:
                _parse_json_example(block)
            except json.JSONDecodeError as e:
                broken.append("block {}: {}".format(index, e))
        assert broken == [], "{} has invalid JSON examples: {}".format(source, broken)


class TestLanguageConsistency:
    @pytest.mark.parametrize("source", PIONEER_DOCUMENTS)
    def test_section_structure_matches(self, source):
        ja = SECTION_PATTERN.findall(_read("ja", source))
        en = SECTION_PATTERN.findall(_read("en", source))
        assert ja == en

    @pytest.mark.parametrize("source", PIONEER_DOCUMENTS)
    def test_json_examples_match(self, source):
        ja_blocks = _json_blocks(_read("ja", source))
        en_blocks = _json_blocks(_read("en", source))
        assert len(ja_blocks) == len(en_blocks)
        for ja_block, en_block in zip(ja_blocks, en_blocks):
            ja_values = _parse_json_example(ja_block)
            en_values = _parse_json_example(en_block)
            assert len(ja_values) == len(en_values)
            for ja_value, en_value in zip(ja_values, en_values):
                assert _keys(ja_value) == _keys(en_value)


def _keys(value):
    if isinstance(value, dict):
        return {k: _keys(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_keys(v) for v in value]
    return None

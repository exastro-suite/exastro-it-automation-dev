////////////////////////////////////////////////////////////////////////////////////////////////////
//
//   Exastro IT Automation / ai_assistant_tool_show_compare.js
//
//   -----------------------------------------------------------------------------------------------
//
//   Copyright 2026 NEC Corporation
//
//   Licensed under the Apache License, Version 2.0 (the "License");
//   you may not use this file except in compliance with the License.
//   You may obtain a copy of the License at
//
//       http://www.apache.org/licenses/LICENSE-2.0
//
//   Unless required by applicable law or agreed to in writing, software
//   distributed under the License is distributed on an "AS IS" BASIS,
//   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
//   See the License for the specific language governing permissions and
//   limitations under the License.
//
////////////////////////////////////////////////////////////////////////////////////////////////////

// 画面専用ツール「show_compare」（比較実行（MCPツール compare-execute）の結果の表示）。
//
// ・MCPサーバーではなく画面側（このクラス）で実行するツール。ツール定義（LLMへ渡す内容）と
//   その動作を1ファイルにまとめている。
// ・LLMが compare-execute から受け取った result.data を、加工せずそのまま受け取り、
//   チャット欄にホスト単位の比較表（元の比較画面と同じ見た目）を表示する。
//   差分の判定は ITA 側（compare-execute の結果の _data_diff_flg 等）に従う。画面側では判定しない。
// ・ファイルアップロード項目に差分があるときは、行に「ファイル差分詳細」ボタンを出す。
//   ボタンは画面から直接 ITA の比較API（/menu/compare_execute/compare/execute/file/）を呼び、
//   差分をダイアログで表示する（LLMは介さない）。
// ・Excelダウンロードは、通常の比較画面と同じAPI（compare/execute/output）で、比較実行と同じ条件で作り直したExcelを取得する。
// ・表示内容そのものはLLMには返らない（表示した旨とホストごとの差分有無のみ返す）。
// ・履歴復元時も同じ吹き出しを再表示する。
class AiAssistantToolShowCompare {
/*
##################################################
   ツール定義
##################################################
*/
static get toolName() {
    return 'show_compare';
}
// ファイル差分のAPIに使うメニュー（比較実行メニューのREST名）
static get COMPARE_MENU() {
    return 'compare_execute';
}
// LLMへ渡すツール定義（MCPのtools/listと同じ形式。inputSchemaはLLM層でinput_schemaへ変換される）
static get definition() {
    return {
        name: AiAssistantToolShowCompare.toolName,
        description: 'MCPツール compare-execute の比較結果を、ユーザーの画面（チャット欄）に表示するための画面専用ツール。'
            + 'compare-execute の結果データ（result.data）を、加工・要約・省略せずそのまま data に渡すこと。'
            + '比較名（compare）と基準日時（base_date_1、base_date_2）は compare-execute に渡した値を必ず添えること（基準日時が最新の場合は空文字）。'
            + '差分のあるホスト・項目の強調や、ファイル項目の差分（ファイル差分詳細ボタン）は画面側で自動的に行われる。'
            + 'このツールで表示した結果と同じ内容を、テキスト応答（Markdown）や display_html で重複して出力してはいけない。'
            + '表示後は、差異の要点（差分件数や気になる値）を短い文章で補足するだけに留めること。'
            + '注意: 表示内容はLLMには返らない（表示した旨とホストごとの差分有無のみ返る）。ファイル差分詳細ボタンが押されたかどうかも分からない。',
        inputSchema: {
            type: 'object',
            properties: {
                compare: {
                    type: 'string',
                    description: '比較名（compare-execute に渡した compare）。'
                },
                base_date_1: {
                    type: 'string',
                    description: '基準日時1（compare-execute に渡した base_date_1）。最新を指定した場合は空文字。'
                },
                base_date_2: {
                    type: 'string',
                    description: '基準日時2（compare-execute に渡した base_date_2）。最新を指定した場合は空文字。'
                },
                data: {
                    type: 'object',
                    description: 'compare-execute の結果データ（result.data）をそのまま渡す。config、compare_data、compare_diff_flg を含む。'
                }
            },
            required: [ 'compare', 'data' ]
        }
    };
}
/*
##################################################
   Constructor
##################################################
*/
// chat … AiAssistantChat（吹き出しの生成・スクロールはチャット側に委ねる）
constructor( chat ) {
    this.chat = chat;
}
/*
##################################################
   実行
##################################################
*/
// 比較表の吹き出しを表示し、LLMには表示した旨とホストごとの差分有無だけを tool_result で返す。
execute( toolUse ) {
    const data = this.normalize( toolUse );

    if ( !data.hosts.length ) {
        return {
            type: 'tool_result',
            tool_use_id: toolUse.id ?? '',
            is_error: true,
            content: 'data is required (the result.data of compare-execute, including config / compare_data / compare_diff_flg)'
        };
    }

    // 待機中（思考中）インジケータが残っていれば消してから表示する。
    this.chat.elements.chatList
        ?.querySelectorAll('.aiAssistantChatItemLoading')
        .forEach(( item ) => item.remove() );

    const el = this.appendElement( data );
    if ( el ) setTimeout(() => { this.chat.scrollChatArea( el ); }, 100 );

    const summary = data.hosts.map(( host ) => `${host.name}: ${( host.diff )? 'diff': 'no diff'}`).join(', ');
    return {
        type: 'tool_result',
        tool_use_id: toolUse.id ?? '',
        content: `${getMessage.FTE14466} (${summary})`
    };
}
/*
##################################################
   履歴からの復元
##################################################
*/
// 履歴復元時は、保存された入力から比較表を再表示する（tool_result は返さない）。
resume( toolUse ) {
    const data = this.normalize( toolUse );
    if ( !data.hosts.length ) return;
    this.appendElement( data );
}
/*
##################################################
   入力の整形
##################################################
*/
// 値を表示用の文字列にする。値なし（null/未定義）は null のまま返す。
cellValue( value ) {
    if ( value === undefined || value === null ) return null;
    if ( typeof value === 'object') return JSON.stringify( value );
    return String( value );
}
// ツール入力（compare-execute の result.data）を、描画に使う形へ整える。
// ・LLMが result 全体（{ data: ... }）や JSON 文字列で渡してきた場合も受け付ける。
// ・項目の並びは config.target_column_info の順。差分フラグが null（比較対象外）の項目は、そのホストでは空欄にする。
// ・ファイル項目は、値の差分またはファイル内容の差分のどちらかがあれば差分として扱う（元の比較画面と同じ）。
normalize( toolUse ) {
    const input = toolUse?.arguments ?? toolUse?.input ?? {};
    const text = ( v ) => ( typeof v === 'string')? v.trim(): '';

    let src = input.data;
    if ( typeof src === 'string') {
        try { src = JSON.parse( src ); } catch ( e ) { src = null; }
    }
    if ( src && typeof src === 'object' && !src.compare_data && src.data && typeof src.data === 'object') src = src.data;
    src = ( src && typeof src === 'object')? src: {};

    const config = ( src.config && typeof src.config === 'object')? src.config: {},
          compareData = ( src.compare_data && typeof src.compare_data === 'object')? src.compare_data: {},
          diffFlags = ( src.compare_diff_flg && typeof src.compare_diff_flg === 'object')? src.compare_diff_flg: {},
          cols = Array.isArray( config.target_column_info )? config.target_column_info: [],
          menus = Array.isArray( config.target_menus )? config.target_menus: [];

    const hosts = [];
    for ( const [ hostName, host ] of Object.entries( compareData ) ) {
        if ( !host || typeof host !== 'object') continue;
        const flags = host._data_diff_flg ?? {},
              fileFlags = host._file_compare_execute_flg ?? {},
              fileInfos = host._file_compare_execute_info ?? {},
              data1 = host.target_data_1 ?? {},
              data2 = host.target_data_2 ?? {};
        const rows = [];
        let diffCount = 0;
        for ( const col of cols ) {
            const name = String( col?.col_name ?? '');
            if ( !name ) continue;
            const flag = flags[ name ];
            if ( flag === null || flag === undefined ) continue;
            const fileDiff = ( fileFlags[ name ] === true ),
                  isFile = ( col.file_flg === true ),
                  diff = isFile? ( flag === true || fileDiff ): ( flag === true );
            if ( diff ) diffCount++;
            // ファイルの取得先（compare-execute の結果の file_target）。ファイルがある側だけ、ダウンロード・プレビューできる
            const target = fileInfos[ name ]?.file_target ?? {},
                  fileOf = ( t ) => ( isFile && t && typeof t.file_name === 'string' && t.file_name !== '' && t.menu_name_rest && t.uuid && t.column_name_rest )
                      ? { menu: String( t.menu_name_rest ), uuid: String( t.uuid ), column: String( t.column_name_rest ) }: null;
            rows.push({
                name: name,
                a: this.cellValue( data1[ name ] ),
                b: this.cellValue( data2[ name ] ),
                fileA: fileOf( target.target_data_1 ),
                fileB: fileOf( target.target_data_2 ),
                diff: diff,
                // ファイル内容の差分を確認できる項目（ファイル項目でファイル比較に差分がある）
                fileDiff: ( isFile && fileDiff && fileInfos[ name ]?.parameter )? fileInfos[ name ]: null
            });
        }
        // compare_diff_flg が無い場合は、項目の差分の有無から決める
        const hostDiff = ( typeof diffFlags[ hostName ] === 'boolean')? diffFlags[ hostName ]: ( diffCount > 0 );
        hosts.push({ name: hostName, diff: hostDiff, diffCount: diffCount, cells: new Map( rows.map(( row ) => [ row.name, row ]) ) });
    }

    // 表の行（項目）は全ホストで共通。項目の並びは config.target_column_info の順で、いずれかのホストに値がある項目だけにする
    const names = [];
    for ( const col of cols ) {
        const name = String( col?.col_name ?? '');
        if ( name && !names.includes( name ) && hosts.some(( host ) => host.cells.has( name )) ) names.push( name );
    }

    // 基準日時は、LLMが渡した値を優先し、無い（最新指定で空文字・省略）ときは比較結果の「オペレーション/基準日時」から補う。
    // （LLMの入力に依存すると、ライブ表示と履歴復元で日時の有無が食い違うため）
    const dateKey = ( data ) => Object.keys( data ?? {}).find(( key ) => /(基準日時|base[ _]?date[ _]?time)$/i.test( key ) ),
          dateOf = ( n ) => {
              for ( const host of Object.values( compareData ) ) {
                  const data = host?.[`target_data_${n}`], key = dateKey( data ), value = ( key )? data[ key ]: null;
                  if ( typeof value === 'string' && value.trim() !== '') return value.trim();
              }
              return '';
          };

    const compare = text( input.compare );
    return {
        title: compare,
        names: names,
        sheetA: String( menus[0] ?? ''),
        sheetB: String( menus[1] ?? ''),
        baseDate1: text( input.base_date_1 ) || dateOf( 1 ),
        baseDate2: text( input.base_date_2 ) || dateOf( 2 ),
        hosts: hosts
    };
}
/*
##################################################
   表示バブル
##################################################
*/
// 比較表の吹き出しを生成してチャット欄の末尾へ追加する（ライブ表示・履歴復元で共用）。
appendElement( data ) {
    const chatList = this.chat.elements.chatList;
    if ( !chatList ) return null;

    const el = this.createElement( data );
    // 直前がアシスタントなら連続クラスを付与（他の吹き出しと同じ体裁）
    const prevItem = chatList.lastElementChild;
    if ( prevItem?.classList.contains('aiAssistantChatAssistantMessage') ) {
        el.classList.add('aiAssistantChatAssistantMessageChain');
    }
    chatList.append( el );
    AiAssistantCompareTable.markClamped( el );
    AiAssistantCompareTable.fitGroupHeadSticky( el );
    AiAssistantCompareTable.bindFileEvents( el );
    AiAssistantCompareTable.fitFullWidth( el );
    return el;
}
// 値のセル用HTML。値は必ずエスケープする。
// 「値がない」状態は文字ではなくバッジで表し、文字列の "null" や空欄と見分けられるようにする。
// ・null  … 枠付き斜体の「NULL」バッジ
// ・空文字 … 破線枠の「空文字」バッジ
valueHtml( value, file ) {
    // ファイル項目（ファイルの取得先が分かるとき）：ファイル名のリンク＋プレビューボタン
    if ( file && typeof value === 'string' && value !== '') return AiAssistantCompareTable.fileHtml( value, file );
    if ( value === null ) return '<span class="aiAssistantChatCompareBadgeValue aiAssistantChatCompareNull">NULL</span>';
    if ( value === '') return AiAssistantCompareTable.emptyBadgeHtml();
    return fn.escape( value );
}
// シート名（＋基準日時）の見出しHTML
sheetHtml( sheet, baseDate ) {
    return fn.escape( sheet ) + (( baseDate )? `<div class="aiAssistantChatCompareOperation">${fn.escape( baseDate )}</div>`: '');
}
// 差分バッジのHTML
badgeHtml( diff, count ) {
    return `<div class="aiAssistantChatCompareBadge${( diff )? ' aiAssistantChatCompareBadgeDiff': ''}">`
        + `${( diff )? ( count? getMessage.FTE14467( count ): getMessage.FTE06019 ): getMessage.FTE14468}</div>`;
}
// 吹き出し（アシスタントメッセージ枠 ＋ 見出し ＋ 比較表）を生成する。
// クラス名は元の比較画面（compare.js）に合わせる。表は1つで、左端に項目名の列（横スクロールしても固定）、
// その右にホストごとのまとまり（差分／シート1／シート2）を横に並べ、項目名とホストの間・ホスト間に4pxの隙間を空ける。
// ホスト名は、各まとまりの「差分」「シート名」の上に表示する。
createElement( data ) {
    const el = this.chat.createAssistantMessageElement('', false );
    const inner = el.querySelector('.aiAssistantChatAssistantMessageInner');
    inner.classList.add('aiAssistantChatCompareInner');

    // 見出し（比較名 ＋ 全体の差分の有無）
    const total = data.hosts.reduce(( sum, host ) => sum + host.diffCount, 0 ),
          anyDiff = data.hosts.some(( host ) => host.diff );
    const header = document.createElement('div');
    header.className = 'aiAssistantChatCompareHeader';
    header.innerHTML = `<div class="aiAssistantChatCompareTitle">${fn.escape( data.title || getMessage.FTE06029 )}</div>`
        + this.badgeHtml( anyDiff, total );
    // PDFダウンロード・Excelダウンロードのボタン（差分バッジの右）
    AiAssistantCompareTable.appendMenuButtons( header );
    inner.append( header );
    AiAssistantCompareTable.bindMenuEvents( el, () => this.outputExcel( data ) );

    const sheet1 = this.sheetHtml( data.sheetA, data.baseDate1 ),
          sheet2 = this.sheetHtml( data.sheetB, data.baseDate2 );
    // ホストの切り替え（タブ）で表示・非表示にするため、ホストに属するセルには data-host（ホストの番号）を付ける
    const gapTh = ( rowspan, hostIndex ) => `<th class="aiAssistantChatCompareGap" data-host="${hostIndex}"${( rowspan )? ` rowspan="${rowspan}"`: ''}></th>`;

    // ヘッダー（1段目：項目＋ホスト名、2段目：差分／シート名）
    let head1 = `<th class="tHeadTh th aiAssistantChatCompareItemHead" rowspan="2"><div class="ci">${getMessage.FTE06024}</div></th>`,
        head2 = '';
    data.hosts.forEach(( host, hostIndex ) => {
        head1 += gapTh( 2, hostIndex );
        head1 += `<th class="tHeadGroup tHeadTh th aiAssistantChatCompareHostHead" data-host="${hostIndex}" colspan="3"><div class="ci">${fn.escape( host.name )}</div></th>`;
        head2 += `<th class="tHeadTh th aiAssistantChatCompareCenterHead" data-host="${hostIndex}"><div class="ci">${getMessage.FTE06019}</div></th>`
            + `<th class="tHeadTh th" data-host="${hostIndex}"><div class="ci">${sheet1}</div></th>`
            + `<th class="tHeadTh th" data-host="${hostIndex}"><div class="ci">${sheet2}</div></th>`;
    });

    // 本体（行＝項目。項目名の列は全ホスト共通）
    const body = data.names.map(( name, rowIndex ) => {
        const rowDiff = data.hosts.some(( host ) => host.cells.get( name )?.diff );
        let tr = '<tr class="tBodyTr tr">'
            + `<th class="tBodyTh th aiAssistantChatCompareItemName${( !rowDiff )? ' differenceTr': ''}"><div class="ci">${fn.escape( name )}</div></th>`;
        data.hosts.forEach(( host, hostIndex ) => {
            tr += `<td class="aiAssistantChatCompareGap" data-host="${hostIndex}"></td>`;
            const cell = host.cells.get( name );
            if ( !cell ) {
                // そのホストに項目が無い場合は空欄（差分とは数えない）
                tr += `<td class="tBodyTd td differenceTr" data-host="${hostIndex}"><div class="ci"></div></td>`.repeat( 3 );
                return;
            }
            const cls = ( !cell.diff )? ' differenceTr': '';
            // 差分の印。ファイル内容に差分があるときは、印（チェック）自体をファイル差分詳細ボタンにする
            // （ホバーすると ITA 共通のポップアップで「ファイル差分詳細」と表示する）
            const mark = ( cell.fileDiff )
                ? fn.html.iconButton('check', '', 'itaButton popup aiAssistantChatCompareFileDiffButton', { host: hostIndex, row: rowIndex, title: getMessage.FTE06026 })
                : `<div class="compareItemDiffMark">${fn.html.icon(( cell.diff )? 'check': 'minus')}</div>`;
            tr += `<td class="tBodyTd td${cls}" data-host="${hostIndex}" data-flag="${cell.diff}"><div class="ci"><div class="aiAssistantChatCompareDiffCell">${mark}</div></div></td>`
                + `<td class="tBodyTd td${cls}" data-host="${hostIndex}"><div class="ci">${this.valueHtml( cell.a, cell.fileA )}</div></td>`
                + `<td class="tBodyTd td${cls}" data-host="${hostIndex}"><div class="ci">${this.valueHtml( cell.b, cell.fileB )}</div></td>`;
        });
        return tr + '</tr>';
    }).join('');

    const block = document.createElement('div');
    block.className = 'comparaResultBlock compareOpen';
    block.innerHTML = '<div class="commonBody commonScroll">'
        + '<table class="table">'
        + `<thead class="thead"><tr class="theadTr tr">${head1}</tr><tr class="theadTr tr">${head2}</tr></thead>`
        + `<tbody class="tbody">${body}</tbody>`
        + '</table></div>';
    // ホスト切り替えのタブ（見出しと表の間）。ホストが1つだけのときは切り替える意味がないため出さない
    if ( data.hosts.length > 1 ) inner.append( this.createTabs( el, block, data ) );
    inner.append( block );

    // ファイル差分詳細ボタン（イベント委譲。長い値の展開／省略・ファイルのダウンロード／プレビューは共通処理が受け持つ）
    block.addEventListener('click', ( event ) => {
        const button = event.target.closest('.aiAssistantChatCompareFileDiffButton');
        if ( !button ) return;
        const cell = data.hosts[ Number( button.dataset.host ) ]?.cells.get( data.names[ Number( button.dataset.row ) ] );
        if ( cell?.fileDiff ) this.openFileDiff( button, cell.fileDiff );
    });

    return el;
}
// ホスト切り替えのタブ。「すべて」と各ホスト名を横に並べ（溢れたら折り返す）、選択したホストの列だけを表示する。
// 表は作り直さず、ホストの列（data-host）の表示・非表示だけを切り替える（イベントや固定位置の設定を保つため）。
createTabs( el, block, data ) {
    const tabs = document.createElement('div');
    tabs.className = 'aiAssistantChatCompareTabs';
    tabs.setAttribute('role', 'tablist');
    // 各ホストのタブには、ホスト名の後ろに差分の印を付ける（表の差分の印と同じ色のアイコン）。
    // 差分あり：チェック＋件数、差分なし：マイナス。説明の文字は title に持たせる
    const badge = ( host ) => `<span class="aiAssistantChatCompareTabMark" data-flag="${host.diff}"`
        + ` title="${fn.escape( ( host.diff )? ( host.diffCount? getMessage.FTE14467( host.diffCount ): getMessage.FTE06019 ): getMessage.FTE14468 )}">`
        + `${fn.html.icon(( host.diff )? 'check': 'minus')}`
        + `${( host.diff && host.diffCount )? `<span class="aiAssistantChatCompareTabCount">${getMessage.FTE14476( host.diffCount )}</span>`: ''}</span>`;
    const items = [{ value: '', label: getMessage.FTE14475, badge: '' }]
        .concat( data.hosts.map(( host, index ) => ({ value: String( index ), label: host.name, badge: badge( host ) }) ) );
    tabs.innerHTML = items.map(( item ) => `<button type="button" role="tab" class="aiAssistantChatCompareTab" data-value="${item.value}">`
        + `<span class="aiAssistantChatCompareTabName"><span class="aiAssistantChatCompareTabLabel">${fn.escape( item.label )}</span>${item.badge}</span></button>`).join('');

    const select = ( value ) => {
        tabs.querySelectorAll('.aiAssistantChatCompareTab').forEach(( tab ) => {
            const active = ( tab.dataset.value === value );
            tab.classList.toggle('aiAssistantChatCompareTabActive', active );
            tab.setAttribute('aria-selected', String( active ));
        });
        block.querySelectorAll('[data-host]').forEach(( cell ) => {
            cell.hidden = ( value !== '' && cell.dataset.host !== value );
        });
        // 最後に表示されるホストの列は、右端の線を実線にする（隠れた列が末尾にあっても、右端の線が消えないようにする）
        const lastHost = ( value !== '' )? value: String( data.hosts.length - 1 );
        block.querySelectorAll('.tBodyTd').forEach(( cell ) => {
            cell.classList.toggle('aiAssistantChatCompareHostLast', cell.dataset.host === lastHost );
        });
        // 表の大きさが変わるため、位置や幅を測り直す（非表示だったセルは省略の判定もやり直す）
        AiAssistantCompareTable.markClamped( el );
        AiAssistantCompareTable.fitGroupHeadSticky( el );
        AiAssistantCompareTable.fitFullWidth( el );
    };
    tabs.addEventListener('click', ( event ) => {
        const tab = event.target.closest('.aiAssistantChatCompareTab');
        if ( tab && !tab.classList.contains('aiAssistantChatCompareTabActive') ) select( tab.dataset.value );
    });
    // 初期表示は「すべて」。DOMへ追加される前なので、選択状態だけ反映する（再計測は appendElement 側で行われる）
    tabs.querySelector('.aiAssistantChatCompareTab').classList.add('aiAssistantChatCompareTabActive');
    tabs.querySelector('.aiAssistantChatCompareTab').setAttribute('aria-selected', 'true');
    return tabs;
}
/*
##################################################
   Excelダウンロード
##################################################
*/
// 通常の比較画面の「比較結果ダウンロード（Excel）」と同じAPI（compare/execute/output）で、サーバーが作ったExcelを取得する。
// 比較実行と同じ条件（比較名・基準日時1、2・ホスト）で呼び、ファイル名もサーバーが決めたものを使う。
async outputExcel( data ) {
    const file = await fn.getFile(
        `/menu/${AiAssistantToolShowCompare.COMPARE_MENU}/compare/execute/output/?file=binary`,
        'POST',
        {
            compare: data.title,
            base_date_1: data.baseDate1,
            base_date_2: data.baseDate2,
            host: data.hosts.map(( host ) => host.name )
        },
        { title: getMessage.FTE00185 }
    );
    fn.download('file', file, fn.cv( file.name, '') );
}
/*
##################################################
   ファイル差分
##################################################
*/
// ファイル差分詳細ボタン：compare-execute の結果に含まれる再実行用パラメータで、
// 画面から直接ファイル比較APIを呼び、差分（unified diff）をダイアログで表示する。
async openFileDiff( button, fileInfo ) {
    button.disabled = true;
    try {
        // Diff2Html は、チャットを開いた画面によっては未読込のため、必要になったときに読み込む
        if ( typeof Diff2Html === 'undefined') {
            await fn.loadAssets([
                { type: 'js', url: '/_/ita/lib/diff2html/diff2html.min.js'},
                { type: 'css', url: '/_/ita/lib/diff2html/diff2html.css'}
            ]);
        }
        const result = await fn.fetch(`/menu/${AiAssistantToolShowCompare.COMPARE_MENU}/compare/execute/file/`, null, 'POST', fileInfo.parameter );

        const diffHtml = Diff2Html.html( result.unified_diff.diff_result, {
            drawFileList: false,
            matching: 'lines',
            outputFormat: 'side-by-side',
        });

        const config = {
            className: 'diffModal',
            mode: 'modeless',
            position: 'center',
            header: {
                title: getMessage.FTE06030
            },
            width: '1600px',
            footer: {
                button: {
                    cancel: { text: getMessage.FTE06031, action: 'normal'},
                    print: { text: getMessage.FTE06034, action: 'normal'}
                }
            }
        };
        const func = {
            print: () => {
                modal.printBody();
            },
            cancel: () => {
                button.disabled = false;
                modal.close();
                modal = null;
            }
        };
        let modal = new Dialog( config, func );
        modal.open( diffHtml );
    } catch ( error ) {
        if ( fn.typeof( error ) === 'object' && fn.typeof( error.message ) === 'string') {
            alert( error.message );
        } else {
            window.console.error( error );
        }
        button.disabled = false;
    }
}
}

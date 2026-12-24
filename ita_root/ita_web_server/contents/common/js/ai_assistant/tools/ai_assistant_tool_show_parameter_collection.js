////////////////////////////////////////////////////////////////////////////////////////////////////
//
//   Exastro IT Automation / ai_assistant_tool_show_parameter_collection.js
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

// 画面専用ツール「show_parameter_collection」（パラメータ集の表示）。
//
// ・MCPサーバーではなく画面側（このクラス）で実行するツール。ツール定義（LLMへ渡す内容）と
//   その動作を1ファイルにまとめている。
// ・LLMが取得したパラメータシートの値を、ホスト基準（ホストモード）またはオペレーション基準
//   （オペレーションモード）でまとめた表として、チャット欄に表示する。
//   LLMがHTMLを組み立てる（display_html）と表示がブレるため、表の構成・スタイルはこちらで固定する。
// ・表はパラメータシートごとに1つ。左端に項目名の列（横スクロールしても固定）、その右にグループ
//   （ホストモード＝ホスト／オペレーションモード＝オペレーション）ごとのまとまりを横に並べ、
//   まとまりの中は列（ホストモード＝オペレーション／オペレーションモード＝ホスト）に分かれる。
// ・ユーザーがホスト／オペレーションをピンポイントで指定した場合は、LLMが対象だけを渡す。
// ・ファイル項目は、元のパラメータ集と同じく「ファイル名のリンク（ダウンロード）＋虫眼鏡ボタン（プレビュー）」で表示する。
//   ファイルの中身はLLMには渡さず、ユーザーが押したときに画面側が取得する（/menu/{メニューREST名}/{uuid}/{項目REST名}/file/）。
// ・表の見た目は show_compare と同じクラス・CSS（ai_assistant.css）を使う。
// ・表示内容そのものはLLMには返らない（表示した旨のみ返す）。
// ・履歴復元時も同じ吹き出しを再表示する。
class AiAssistantToolShowParameterCollection {
/*
##################################################
   ツール定義
##################################################
*/
static get toolName() {
    return 'show_parameter_collection';
}
// LLMへ渡すツール定義（MCPのtools/listと同じ形式。inputSchemaはLLM層でinput_schemaへ変換される）
static get definition() {
    return {
        name: AiAssistantToolShowParameterCollection.toolName,
        description: 'パラメータシートの値（パラメータ集）を、ホスト基準またはオペレーション基準でまとめた表として、ユーザーの画面（チャット欄）に表示するための画面専用ツール。'
            + 'ユーザーが「ホストごとの構成情報を見せて」「オペレーションごとのパラメータを一覧にして」などと求めたときに使う。'
            + '同じ目的で display_html を使って表を自作してはいけない（表示がブレるため、必ずこのツールで表示すること）。'
            + '事前に、既存のツールで各パラメータシートの値（ホスト・オペレーションごとの各項目の値）を取得しておくこと。'
            + '表はパラメータシートごとに1つ表示され、行は項目名、列は mode に応じて次のように並ぶ。\n'
            + '・mode="host"（ホストモード）: 上段＝ホスト、下段＝そのホストのオペレーション。\n'
            + '・mode="operation"（オペレーションモード）: 上段＝オペレーション、下段＝そのオペレーションのホスト。\n'
            + 'ユーザーからホストがピンポイントで指定された場合は、そのホストだけを（ホストモードでは groups を1つに）絞って渡すこと。'
            + 'オペレーションがピンポイントで指定された場合も同様に、そのオペレーションだけに絞って渡すこと。'
            + '指定がなければ、取得できた全ホスト・全オペレーションを渡すこと。'
            + 'グループ（上段）の並び順・列（下段）の並び順・項目の並び順は、渡した順がそのまま表示順になる。'
            + '繰り返し項目は "項目名[1]"、"項目名[2]" のように別々の項目として渡すこと。'
            + '値がない（そのグループ・列にその項目の値が登録されていない）項目は、渡さないか value を null にすること（画面では「-」と表示される）。'
            + 'オペレーション（mode="host" の列、mode="operation" の上段）には、オペレーション一覧の「最終実行日時」（なければ「実行予定日時」）を date に渡すこと。'
            + '渡すとオペレーション名の下に日時が2段で表示される（ホストには date を渡さない）。取得できないときは省略してよい。'
            + 'ファイルアップロード項目（値がファイル名のもの）は、value にファイル名を渡し、あわせて file にそのファイルの場所'
            + '（入力用メニューのREST名・レコードのuuid・項目のREST名）を渡すこと。渡すと、ファイル名のリンク（ダウンロード）と'
            + 'プレビュー用の虫眼鏡ボタンが表示される。file を渡さない場合は、ファイル名の文字だけが表示される。\n'
            + 'パラメータシートごとに項目名は異なってよい（シートごとに行が組まれる）。'
            + 'このツールで表示した表と同じ内容を、テキスト応答（Markdown）で重複して出力してはいけない。テキスト側は短い導入・補足のみに留めること。'
            + '注意: 表示内容はLLMには返らない（表示した旨のみ返る）。',
        inputSchema: {
            type: 'object',
            properties: {
                mode: {
                    type: 'string',
                    enum: [ 'host', 'operation' ],
                    description: '表示モード。"host"＝ホスト基準（上段がホスト、下段がオペレーション）、"operation"＝オペレーション基準（上段がオペレーション、下段がホスト）。'
                },
                title: {
                    type: 'string',
                    description: '表全体の見出し（任意）。例：「ホスト別の構成情報」。省略時は表示モードに応じた見出しを自動で付ける。'
                },
                sheets: {
                    type: 'array',
                    description: '表示するパラメータシートの一覧。この順に上から表が並ぶ。',
                    items: {
                        type: 'object',
                        properties: {
                            name: {
                                type: 'string',
                                description: 'パラメータシート名。'
                            },
                            groups: {
                                type: 'array',
                                description: '上段のまとまり。mode="host" ならホスト、mode="operation" ならオペレーション。',
                                items: {
                                    type: 'object',
                                    properties: {
                                        name: {
                                            type: 'string',
                                            description: 'ホスト名（mode="host"）またはオペレーション名（mode="operation"）。'
                                        },
                                        date: {
                                            type: 'string',
                                            description: 'オペレーションの日時（mode="operation" のときのみ）。最終実行日時、なければ実行予定日時。例："2026/11/20 10:00:00"。'
                                        },
                                        columns: {
                                            type: 'array',
                                            description: 'このグループの下段の列。mode="host" ならオペレーション、mode="operation" ならホスト。',
                                            items: {
                                                type: 'object',
                                                properties: {
                                                    name: {
                                                        type: 'string',
                                                        description: 'オペレーション名（mode="host"）またはホスト名（mode="operation"）。'
                                                    },
                                                    date: {
                                                        type: 'string',
                                                        description: 'オペレーションの日時（mode="host" のときのみ）。最終実行日時、なければ実行予定日時。例："2026/11/20 10:00:00"。'
                                                    },
                                                    values: {
                                                        type: 'array',
                                                        description: 'この列の項目ごとの値。項目（行）の表示順はこの並び順（最初に登場した順）になる。',
                                                        items: {
                                                            type: 'object',
                                                            properties: {
                                                                name: {
                                                                    type: 'string',
                                                                    description: '項目名。繰り返し項目は "項目名[1]" のように区別する。'
                                                                },
                                                                value: {
                                                                    type: [ 'string', 'number', 'boolean', 'null' ],
                                                                    description: '値。値が無い場合は null。ファイル項目の場合はファイル名。'
                                                                },
                                                                file: {
                                                                    type: 'object',
                                                                    description: 'ファイル項目の場合のみ。ファイルを取得するための情報。',
                                                                    properties: {
                                                                        menu_name_rest: {
                                                                            type: 'string',
                                                                            description: 'そのパラメータシート（入力用メニュー）のREST名。ホストグループ用のシートは、ホストグループ用の入力用メニューのREST名。'
                                                                        },
                                                                        uuid: {
                                                                            type: 'string',
                                                                            description: 'ファイルを持つレコードのuuid。'
                                                                        },
                                                                        column_name_rest: {
                                                                            type: 'string',
                                                                            description: 'ファイル項目のREST名（レコードのキー名）。'
                                                                        }
                                                                    },
                                                                    required: [ 'menu_name_rest', 'uuid', 'column_name_rest' ]
                                                                }
                                                            },
                                                            required: [ 'name' ]
                                                        }
                                                    }
                                                },
                                                required: [ 'name', 'values' ]
                                            }
                                        }
                                    },
                                    required: [ 'name', 'columns' ]
                                }
                            }
                        },
                        required: [ 'name', 'groups' ]
                    }
                }
            },
            required: [ 'mode', 'sheets' ]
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
// 表の吹き出しを表示し、LLMには表示した旨だけを tool_result で返す。
execute( toolUse ) {
    const data = this.normalize( toolUse );

    if ( !data.sheets.length ) {
        return {
            type: 'tool_result',
            tool_use_id: toolUse.id ?? '',
            is_error: true,
            content: 'sheets is required (at least one sheet with groups and columns)'
        };
    }

    // 待機中（思考中）インジケータが残っていれば消してから表示する。
    this.chat.elements.chatList
        ?.querySelectorAll('.aiAssistantChatItemLoading')
        .forEach(( item ) => item.remove() );

    const el = this.appendElement( data );
    if ( el ) setTimeout(() => { this.chat.scrollChatArea( el ); }, 100 );

    return {
        type: 'tool_result',
        tool_use_id: toolUse.id ?? '',
        content: getMessage.FTE14472
    };
}
/*
##################################################
   履歴からの復元
##################################################
*/
// 履歴復元時は、保存された入力から表を再表示する（tool_result は返さない）。
resume( toolUse ) {
    const data = this.normalize( toolUse );
    if ( !data.sheets.length ) return;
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
// 項目名から繰り返し項目の添字を分ける（"app[2]" → { base: "app", index: 2 }）
splitIndex( name ) {
    const m = name.match(/^(.*)\[(\d+)\]$/);
    return ( m )? { base: m[1], index: Number( m[2] ) }: { base: name, index: 0 };
}
// ツール入力を、描画に使う形へ整える。
// ・行（項目）は、シート内の全列の項目の和集合。繰り返し項目（[1]、[2]…）は、LLMが渡した順に関わらず
//   同じ項目名のものを続けて並べる（並びは「項目名が最初に登場した順」→「添字の小さい順」）。
// ・同じ列に同名の項目が複数あるときは、登場順で別の行として扱う。
// ・グループ・列の並びは、LLMが渡した順のまま。
normalize( toolUse ) {
    const input = toolUse?.arguments ?? toolUse?.input ?? {};
    const text = ( v ) => ( typeof v === 'string')? v.trim(): '';
    const list = ( v ) => ( Array.isArray( v )? v: [] ).filter(( o ) => o && typeof o === 'object');

    const mode = ( input.mode === 'operation')? 'operation': 'host';
    const sheets = [];

    for ( const sheet of list( input.sheets ) ) {
        const rowMap = new Map(),
              baseOrder = new Map(),
              groups = [];
        let seq = 0;

        for ( const group of list( sheet.groups ) ) {
            const columns = [];
            for ( const column of list( group.columns ) ) {
                const cells = {},
                      files = {},
                      count = {};
                for ( const item of list( column.values ) ) {
                    const label = String( item.name ?? '');
                    count[ label ] = ( count[ label ] ?? 0 ) + 1;
                    const key = `${label}\u0000${count[ label ]}`;
                    if ( !rowMap.has( key ) ) {
                        const { base, index } = this.splitIndex( label );
                        if ( !baseOrder.has( base ) ) baseOrder.set( base, baseOrder.size );
                        rowMap.set( key, { key, label, order: baseOrder.get( base ), index, seq: seq++ });
                    }
                    cells[ key ] = this.cellValue( item.value );
                    // ファイル項目：場所の3つが揃っているときだけ有効にする
                    const f = item.file;
                    if ( f && typeof f === 'object' && text( f.menu_name_rest ) && text( f.uuid ) && text( f.column_name_rest ) ) {
                        files[ key ] = { menu: text( f.menu_name_rest ), uuid: text( f.uuid ), column: text( f.column_name_rest ) };
                    }
                }
                columns.push({ name: String( column.name ?? ''), date: text( column.date ), cells, files });
            }
            // 列が無いグループは表にできないので、空の列を1つ持たせて見出しだけ表示する
            if ( !columns.length ) columns.push({ name: '', date: '', cells: {}, files: {} });
            groups.push({ name: String( group.name ?? ''), date: text( group.date ), columns });
        }

        if ( !groups.length ) continue;
        const rows = Array.from( rowMap.values() )
            .sort(( x, y ) => ( x.order - y.order ) || ( x.index - y.index ) || ( x.seq - y.seq ));
        sheets.push({ name: String( sheet.name ?? ''), rows, groups });
    }

    return {
        mode: mode,
        title: text( input.title ) || (( mode === 'host')? getMessage.FTE14473: getMessage.FTE14474 ),
        sheets: sheets
    };
}
/*
##################################################
   表示バブル
##################################################
*/
// 吹き出しを生成してチャット欄の末尾へ追加する（ライブ表示・履歴復元で共用）。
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
    AiAssistantCompareTable.bindFileEvents( el );
    AiAssistantCompareTable.fitGroupHeadSticky( el );
    AiAssistantCompareTable.fitFullWidth( el );
    return el;
}
// Excelダウンロード：シートごとに1ワークシート。元のパラメータ集画面の配色に合わせる。
async outputExcel( data ) {
    const workbook = await AiAssistantCompareTable.createWorkbook(),
          usedNames = new Set(),
          style = AiAssistantCompareTable.styleExcelCell;
    const headText = ( name, date ) => ( date )? `${name}\n${date}`: name;

    data.sheets.forEach(( sheet, index ) => {
        // シート名：31文字まで・使えない文字は除く・重複は連番で避ける
        let base = ( sheet.name.replace(/[\\\/\?\*\[\]:]/g, '') || `Sheet${index + 1}`).substring( 0, 28 ),
            sheetName = base.substring( 0, 31 ),
            n = 1;
        while ( usedNames.has( sheetName.toLowerCase() ) ) sheetName = `${base}_${++n}`;
        usedNames.add( sheetName.toLowerCase() );
        const ws = workbook.addWorksheet( sheetName );

        // 見出し（1段目：項目名＋グループ名／2段目：列名）
        const row1 = [ getMessage.FTE06024 ], row2 = [''];
        const merges = [[ 1, 1, 2, 1 ]];
        let col = 2;
        sheet.groups.forEach(( group ) => {
            const len = group.columns.length;
            row1.push( headText( group.name, group.date ) );
            for ( let i = 1; i < len; i++ ) row1.push('');
            group.columns.forEach(( column ) => row2.push( headText( column.name, column.date )));
            if ( len > 1 ) merges.push([ 1, col, 1, col + len - 1 ]);
            col += len;
        });
        ws.addRow( row1 );
        ws.addRow( row2 );
        merges.forEach(( m ) => ws.mergeCells( m[0], m[1], m[2], m[3] ));
        const lastCol = col - 1;

        // 値
        sheet.rows.forEach(( row ) => {
            const values = [ row.label ];
            sheet.groups.forEach(( group ) => group.columns.forEach(( column ) => {
                const v = column.cells[ row.key ];
                values.push(( v === null || v === undefined )? '-': v );
            }));
            ws.addRow( values );
        });

        // スタイル
        for ( let r = 1; r <= ws.rowCount; r++ ) {
            for ( let c = 1; c <= lastCol; c++ ) {
                const cell = ws.getCell( r, c );
                if ( r <= 2 && c === 1 ) style( cell, 'FFFFFF', '4D6B91', 'center');
                else if ( r === 1 ) style( cell, 'FFFFFF', '335581', 'left');
                else if ( r === 2 ) style( cell, 'FFFFFF', '4D6B91', 'center');
                else if ( c === 1 ) style( cell, '002B62', 'E5EAEF', 'left');
                else style( cell, '000000', 'FFFFFF', 'left');
            }
        }
        ws.getColumn( 1 ).width = 30;
        for ( let c = 2; c <= lastCol; c++ ) ws.getColumn( c ).width = 24;
    });

    await AiAssistantCompareTable.downloadWorkbook( workbook, getMessage.FTE11061 );
}
// 値のセル用HTML。LLM由来の値は必ずエスケープする。
// ・値なし（null／その列に項目がない） … 薄い「-」
// ・空文字 … 破線枠の「空文字」バッジ（値なしや文字列の "-" と見分けられるようにする）
valueHtml( value, file ) {
    // ファイル項目（元のパラメータ集の FileUploadColumn と同じ。ファイル名のリンク＋プレビューボタン）
    if ( file && typeof value === 'string' && value !== '') return AiAssistantCompareTable.fileHtml( value, file );
    if ( value === null || value === undefined ) return '<span class="aiAssistantChatParamSetNone">-</span>';
    if ( value === '') return AiAssistantCompareTable.emptyBadgeHtml();
    return fn.escape( value );
}
// 見出しの名前（オペレーションは日時があれば、名前の下に点線を挟んで2段にする。元のパラメータ集画面と同じ）
headNameHtml( name, date ) {
    return fn.escape( name )
        + (( date )? `<div class="aiAssistantChatParamSetDate">${fn.escape( date )}</div>`: '');
}
// 1つのパラメータシートの表（ブロック）を生成する。
// 見出しは2段（1段目：左上の空欄＋グループ名、2段目：列名）。グループの前とグループ間には4pxの隙間を空ける。
createSheetBlock( sheet ) {
    const gap = ( rowspan ) => `<th class="aiAssistantChatCompareGap"${( rowspan )? ` rowspan="${rowspan}"`: ''}></th>`;

    let head1 = `<th class="tHeadTh th aiAssistantChatCompareItemHead" rowspan="2"><div class="ci">${getMessage.FTE06024}</div></th>`,
        head2 = '';
    sheet.groups.forEach(( group ) => {
        head1 += gap( 2 );
        head1 += `<th class="tHeadGroup tHeadTh th aiAssistantChatCompareHostHead" colspan="${group.columns.length}"><div class="ci">${this.headNameHtml( group.name, group.date )}</div></th>`;
        head2 += group.columns.map(( column ) =>
            `<th class="tHeadTh th"><div class="ci">${this.headNameHtml( column.name, column.date )}</div></th>`).join('');
    });

    const body = sheet.rows.map(( row ) => {
        let tr = '<tr class="tBodyTr tr">'
            + `<th class="tBodyTh th aiAssistantChatCompareItemName"><div class="ci">${fn.escape( row.label )}</div></th>`;
        sheet.groups.forEach(( group ) => {
            tr += '<td class="aiAssistantChatCompareGap"></td>';
            tr += group.columns.map(( column ) =>
                `<td class="tBodyTd td"><div class="ci">${this.valueHtml( column.cells[ row.key ] ?? null, column.files[ row.key ] )}</div></td>`).join('');
        });
        return tr + '</tr>';
    }).join('');

    const block = document.createElement('div');
    block.className = 'comparaResultBlock compareOpen aiAssistantChatParamSetBlock';
    // シート名は元のパラメータ集画面（parameterBlockHeader / parameterBlockName）と同じ体裁（表アイコン付きの見出し）
    block.innerHTML = `<div class="aiAssistantChatParamSetSheetHeader"><div class="aiAssistantChatParamSetSheetName">${fn.escape( sheet.name )}</div></div>`
        + '<div class="commonBody commonScroll">'
        + '<table class="table">'
        + `<thead class="thead"><tr class="theadTr tr">${head1}</tr><tr class="theadTr tr">${head2}</tr></thead>`
        + `<tbody class="tbody">${body}</tbody>`
        + '</table></div>';
    return block;
}
// 吹き出し（アシスタントメッセージ枠 ＋ 見出し ＋ シートごとの表）を生成する。
// クラス名・スタイルは show_compare と共通（ai_assistant.css の aiAssistantChatCompareInner 配下）。
createElement( data ) {
    const el = this.chat.createAssistantMessageElement('', false );
    const inner = el.querySelector('.aiAssistantChatAssistantMessageInner');
    inner.classList.add('aiAssistantChatCompareInner');

    // 見出し（タイトル＋表示モード）
    const header = document.createElement('div');
    header.className = 'aiAssistantChatCompareHeader';
    header.innerHTML = `<div class="aiAssistantChatCompareTitle">${fn.escape( data.title )}</div>`
        + `<div class="aiAssistantChatCompareBadge aiAssistantChatParamSetBadge">`
        + `${( data.mode === 'host')? getMessage.FTE14470: getMessage.FTE14471}</div>`;
    // PDFダウンロード・Excelダウンロードのボタン（モードバッジの右）
    AiAssistantCompareTable.appendMenuButtons( header );
    inner.append( header );
    el._paramSetData = data;
    AiAssistantCompareTable.bindMenuEvents( el, () => this.outputExcel( data ) );

    data.sheets.forEach(( sheet ) => inner.append( this.createSheetBlock( sheet )));

    return el;
}
}

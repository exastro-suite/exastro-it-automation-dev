////////////////////////////////////////////////////////////////////////////////////////////////////
//
//   Exastro IT Automation / ai_assistant_tool_open_menu.js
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

// 画面専用ツール「open_menu」（メニューを開く／フィルタを設定して検索する）。
//
// ・MCPサーバーではなく画面側（このクラス）で実行するツール。
// ・ITAの画面は「?menu=メニューのREST名&filter=フィルタのJSON」のURLで、フィルタを設定した状態の
//   一覧を開ける（画面内のリンクでも使われている既存の仕組み）。このツールはそのURLを組み立てて移動する。
//   移動は画面の読み込み直しになるため、MCPツールで登録・更新したデータが最新の状態で表示される。
// ・移動はLLMの応答が終わってから、ユーザーに確認したうえで行う（tool_result を返し、LLMの最後の発言が
//   済んだあと、AiAssistantChat が _pendingNavigation を見て確認ダイアログを出し、OKなら履歴の保存を待って
//   移動する）。キャンセルした場合は移動しない。移動後は、ドロワーが会話を復元する。
// ・履歴復元時は何も表示しない（移動は一度きりの操作のため）。
class AiAssistantToolOpenMenu {
/*
##################################################
   ツール定義
##################################################
*/
static get toolName() {
    return 'open_menu';
}
// LLMへ渡すツール定義（MCPのtools/listと同じ形式）
static get definition() {
    return {
        name: AiAssistantToolOpenMenu.toolName,
        description: 'ユーザーの画面で、指定したITAのメニューを開く。filter を指定すると、そのフィルタ（絞り込み条件）を設定して検索した状態の一覧を表示する。'
            + 'ユーザーが「〜を表示して」「〜を検索して」「〜の画面を開いて」「画面で見せて」など、画面の表示・移動を明示的に求めたときだけ使う。'
            + '【重要】ユーザーが画面の表示を求めていない場合は、絶対に呼び出さないこと。'
            + '登録・更新・廃止・取得などの処理を依頼されただけのときは、処理が終わっても、このツールで結果を画面に表示しようとしない（気を利かせて呼び出さない）。'
            + '結果はチャットの返答で伝える。画面で確認したいかどうかを尋ねるのは構わないが、ユーザーが求めるまでは呼び出さない。'
            + 'メニューの画面は読み込み直されるため、ユーザーが「登録した内容を画面で見たい」などと求めたときは、最新の状態を表示できる。'
            + 'ユーザーが「AIアシスタント画面に戻って」「AIアシスタントのメニューを開いて」などと求めたときは、menu に "ai_assistant"（AIアシスタントのメニュー）を指定する（filter は不要）。この会話はそのまま引き継がれる。'
            + '画面の移動は、この応答（最後の発言）を終えたあと、ユーザーに確認してから行われる（キャンセルされることもある）。呼び出したあと、何をどのように表示するかを簡潔に伝えて応答を終えること。'
            + '【filter が使えるのは標準の一覧メニューのみ】Conductor編集（conductor_class_edit）・Conductor作業確認（conductor_confirmation）・作業状態確認など、独自の画面のメニューでは filter は使えない（指定するとエラーになる）。'
            + 'そのようなメニューでは、filter の代わりに params で対象のIDを指定する。Conductor編集は { "conductor_class_id": "..." }、Conductor作業確認は { "conductor_instance_id": "..." }、作業状態確認は { "execution_no": "..." }。'
            + '名前などで対象を探す必要がある場合は、先にMCPのツールでIDを調べてから params に指定する。filter を使えないメニューでは絞り込みはされないため、「〜で絞り込んで表示する」とは説明しないこと。'
            + '今開いているメニューの情報は会話の先頭に付いている。データの取得・登録・更新はMCPのツールで行い、このツールは「見せる」ためだけに使う。',
        inputSchema: {
            type: 'object',
            properties: {
                menu: {
                    type: 'string',
                    description: '開くメニューのREST名（menu_name_rest。例：movement_list）。今開いているメニューを開き直す場合も、そのREST名を指定する。'
                },
                filter: {
                    type: 'object',
                    description: '設定するフィルタ。キーは項目のREST名（column_name_rest）。値は次のいずれかの形式。'
                        + '(1) { "NORMAL": "文字列" } … 部分一致の検索（テキスト項目）。'
                        + '(2) { "LIST": ["値1", "値2"] } … 選択肢の値で絞り込む（プルダウン項目。値は画面に表示される名称）。'
                        + '(3) { "RANGE": { "START": "開始", "END": "終了" } } … 数値・日時の範囲。'
                        + '廃止済みを含めて探す場合は { "discard": { "NORMAL": "" } }、廃止済みだけは "1"、廃止されていないものだけは "0"。'
                        + '例：{ "movement_name": { "NORMAL": "test" }, "discard": { "NORMAL": "0" } }',
                    additionalProperties: { type: 'object' }
                },
                params: {
                    type: 'object',
                    description: 'filter が使えない独自画面のメニューで、対象を指定するURLパラメータ。メニューごとに指定できるキーが決まっている。'
                        + 'conductor_class_edit: conductor_class_id ／ conductor_confirmation: conductor_instance_id ／ 作業状態確認のメニュー: execution_no。例：{ "conductor_class_id": "xxxx" }',
                    additionalProperties: { type: 'string' }
                }
            },
            required: [ 'menu' ]
        }
    };
}
/*
##################################################
   メニュー（シートタイプ）ごとに使えるURLパラメータ
##################################################
*/
// filter（フィルタ）を受け付けるシートタイプ（ui.js の sheetType() と対応）。
// 0-4:標準 5-6:参照用 11:作業実行 26:イベント履歴 28:標準（ファイル）
static get FILTER_SHEET_TYPES() {
    return ['0', '1', '2', '3', '4', '5', '6', '11', '26', '28'];
}
// 独自画面のシートタイプごとに受け付けるURLパラメータ
// 12:作業状態確認 14:Conductorクラス編集 16:Conductor作業確認
static get PARAM_KEYS() {
    return {
        '12': ['execution_no'],
        '14': ['conductor_class_id'],
        '16': ['conductor_instance_id']
    };
}
// 開いているメニューの文脈（会話の先頭に付ける情報）へ添える、open_menu の使い方の注記。
// シートタイプによって filter / params の可否が違うため、LLMが開く前に把握できるようにする。
static contextNote( sheetType ) {
    const type = String( sheetType ?? '');
    if ( !type ) return '';
    if ( AiAssistantToolOpenMenu.FILTER_SHEET_TYPES.includes( type ) ) {
        return 'open_menu: this menu is a list screen, so open_menu can open it with "filter".';
    }
    const keys = AiAssistantToolOpenMenu.PARAM_KEYS[ type ];
    if ( keys ) {
        return `open_menu: this menu is a dedicated screen that does NOT support "filter" (it is not filtered even if specified). `
            + `To open a specific target, use "params" (${keys.join(', ')}).`;
    }
    return 'open_menu: this menu is a dedicated screen that does NOT support "filter" or "params". Open it only by the menu REST name, and do not tell the user it will be filtered.';
}
/*
##################################################
   Constructor
##################################################
*/
// chat … AiAssistantChat（移動は応答の完了後にチャット側が行う）
constructor( chat ) {
    this.chat = chat;
}
/*
##################################################
   実行
##################################################
*/
// 移動先のURLを組み立てて、チャットへ「応答の完了後に移動する」と預ける。
// LLMには、移動の予約をした旨だけを tool_result で返す。
async execute( toolUse ) {
    const input = toolUse?.arguments ?? toolUse?.input ?? {},
          id = toolUse?.id ?? '';
    const error = ( message ) => ({ type: 'tool_result', tool_use_id: id, is_error: true, content: message });

    const menu = ( typeof input.menu === 'string')? input.menu.trim(): '';
    // メニューのREST名は英数字とアンダースコアのみ（URLへそのまま入れるため厳密に確認する）
    if ( !/^[A-Za-z0-9_]+$/.test( menu ) ) return error('menu must be a menu REST name (letters, digits and underscores only).');

    // メニューのシートタイプを調べる（存在しない・権限がないメニューもここで分かる）
    let sheetType;
    try {
        const info = await fn.fetch(`/menu/${menu}/info/`);
        sheetType = String( info?.menu_info?.sheet_type ?? '');
    } catch ( e ) {
        return error(`The menu "${menu}" cannot be opened (it does not exist, or the user has no permission).`);
    }

    let filter = null;
    if ( input.filter !== undefined && input.filter !== null ) {
        if ( !AiAssistantToolOpenMenu.FILTER_SHEET_TYPES.includes( sheetType ) ) {
            const keys = AiAssistantToolOpenMenu.PARAM_KEYS[ sheetType ];
            return error(`The menu "${menu}" does not support filter. Do not tell the user that it will be filtered.`
                + (( keys )? ` Specify the target with params instead (allowed keys: ${keys.join(', ')}).`: ' Open it without filter.'));
        }
        filter = AiAssistantToolOpenMenu.normalizeFilter( input.filter );
        if ( filter === null ) return error('filter is invalid. See the tool description for the format.');
    }

    let params = null;
    if ( input.params !== undefined && input.params !== null ) {
        const keys = AiAssistantToolOpenMenu.PARAM_KEYS[ sheetType ] ?? [];
        params = AiAssistantToolOpenMenu.normalizeParams( input.params, keys );
        if ( params === null ) {
            return error(( keys.length )
                ? `params is invalid for the menu "${menu}". Allowed keys: ${keys.join(', ')} (string values).`
                : `The menu "${menu}" does not accept params. Open it without params.`);
        }
    }

    const url = AiAssistantToolOpenMenu.buildUrl( menu, filter, params );
    this.chat._pendingNavigation = { url, menu, filtered: !!( filter && Object.keys( filter ).length ) };

    return {
        type: 'tool_result',
        tool_use_id: id,
        content: `The screen will move to the menu "${menu}"`
            + (( filter && Object.keys( filter ).length )? ' with the filter applied': '')
            + ' after this response ends, once the user confirms. Tell the user briefly what will be shown, then finish the response.'
    };
}
/*
##################################################
   URL・フィルタ
##################################################
*/
// 画面（Table）が受け付ける形式（NORMAL / LIST / RANGE）だけを通す。それ以外はnull（無効）。
static normalizeFilter( filter ) {
    if ( !filter || typeof filter !== 'object' || Array.isArray( filter ) ) return null;

    const str = ( v ) => ( typeof v === 'string' || typeof v === 'number')? String( v ): null;
    const result = {};
    for ( const [ rest, cond ] of Object.entries( filter ) ) {
        if ( !/^[A-Za-z0-9_]+$/.test( rest ) || !cond || typeof cond !== 'object') return null;

        if ( cond.NORMAL !== undefined ) {
            const value = str( cond.NORMAL );
            if ( value === null ) return null;
            result[ rest ] = { NORMAL: value };
        } else if ( Array.isArray( cond.LIST ) ) {
            const list = cond.LIST.map( str );
            if ( list.includes( null ) ) return null;
            result[ rest ] = { LIST: list };
        } else if ( cond.RANGE && typeof cond.RANGE === 'object') {
            const range = {};
            if ( cond.RANGE.START !== undefined ) range.START = str( cond.RANGE.START );
            if ( cond.RANGE.END !== undefined ) range.END = str( cond.RANGE.END );
            if ( Object.values( range ).includes( null ) || !Object.keys( range ).length ) return null;
            result[ rest ] = { RANGE: range };
        } else {
            return null;
        }
    }
    return result;
}
// URLパラメータ（許可されたキーのみ・値は文字列／数値）を検証する。不正ならnull。
static normalizeParams( params, allowedKeys ) {
    if ( !params || typeof params !== 'object' || Array.isArray( params ) ) return null;
    const result = {};
    for ( const [ key, value ] of Object.entries( params ) ) {
        if ( !allowedKeys.includes( key ) ) return null;
        if ( typeof value !== 'string' && typeof value !== 'number') return null;
        result[ key ] = String( value );
    }
    return result;
}
// 今のページと同じパスで、メニュー・フィルタ・パラメータを指定したURLを作る（ワークスペースなどは今のパスを引き継ぐ）
static buildUrl( menu, filter, params ) {
    let url = `${location.pathname}?menu=${encodeURIComponent( menu )}`;
    if ( params ) {
        for ( const [ key, value ] of Object.entries( params ) ) url += `&${key}=${encodeURIComponent( value )}`;
    }
    if ( filter && Object.keys( filter ).length ) url += `&filter=${fn.filterEncode( filter )}`;
    return url;
}
/*
##################################################
   履歴からの復元
##################################################
*/
// 移動は一度きりの操作のため、復元時には何もしない。
resume( toolUse ) {
}
}

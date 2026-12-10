////////////////////////////////////////////////////////////////////////////////////////////////////
//
//   Exastro IT Automation / ai_assistant_tool_set_menu_group_icon.js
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

// 画面専用ツール「set_menu_group_icon」（メニューグループのアイコン設定）。
//
// ・MCPサーバーではなく画面側（このクラス）で実行するツール。ツール定義（LLMへ渡す内容）と
//   その動作を1ファイルにまとめている。
// ・LLMが作ったSVGを受け取り、画面側のCanvasでPNGに変換する。画像を出力できないLLMでも、
//   SVG（テキスト）を書ければアイコンを作れる。
// ・変換したPNGをチャット欄に表示してボタンで確認を取り、承認されたら「メニューグループ管理」
//   （menu_group_list）の「パネル用画像」（menu_group_icon）へ登録する。
// ・PNGのバイナリはLLMには返さない（成功・失敗・キャンセルの結果だけを tool_result で返す）。
// ・履歴復元時は何も表示しない（登録は一度きりの操作のため）。
class AiAssistantToolSetMenuGroupIcon {
/*
##################################################
   ツール定義
##################################################
*/
static get toolName() {
    return 'set_menu_group_icon';
}
// 「メニューグループ管理」のREST名
static get MENU() {
    return 'menu_group_list';
}
// 変換後のPNGの一辺の大きさ（px）の既定値・上限
static get DEFAULT_SIZE() {
    return 512;
}
static get MAX_SIZE() {
    return 1024;
}
// LLMへ渡すツール定義（MCPのtools/listと同じ形式）
static get definition() {
    return {
        name: AiAssistantToolSetMenuGroupIcon.toolName,
        description: 'メニューグループのアイコン（ダッシュボードのパネル用画像）を、LLMが作成したSVGから作って設定する画面専用ツール。'
            + 'SVGを画面側でPNGに変換し、ユーザーに見せて確認を取ってから登録する。'
            + 'ユーザーが「メニューグループのアイコンを作って」「アイコンを変更して」などと求めたときに使う。'
            + '対象のメニューグループIDは、先にMCPのツールで調べておくこと。'
            + 'SVGの書き方: ルート要素に xmlns="http://www.w3.org/2000/svg" と viewBox="0 0 512 512" を必ず付ける。'
            + '正方形で、<circle>・<rect>・<path> などの単純な図形で描く。外部のフォント・画像・CSSの参照や <script> は使えない。'
            + '文字は使わず、図形だけで表現すること。背景は透過になるため、必要なら背景の図形を描く。'
            + 'ユーザーが承認しなかった場合は登録されない（cancelled が返る）。その場合はSVGを描き直すか、ユーザーの要望を確認すること。'
            + '注意: PNGの内容はLLMには返らない（結果のみ返る）。'
            + 'メニューグループはメニューが1つも登録されていないとダッシュボードに表示されない。'
            + '登録後に「ダッシュボードに表示される」などと案内せず、メニューをグループに登録して初めて表示されることを伝えること。',
        inputSchema: {
            type: 'object',
            properties: {
                menu_group_id: {
                    type: 'string',
                    description: 'アイコンを設定するメニューグループのID（menu_group_id）。'
                },
                svg: {
                    type: 'string',
                    description: 'アイコンのSVG。xmlns と viewBox="0 0 512 512" を含む完全なSVG文書。'
                },
                size: {
                    type: 'integer',
                    description: `PNGの一辺の大きさ（px）。省略時は ${AiAssistantToolSetMenuGroupIcon.DEFAULT_SIZE}。最大 ${AiAssistantToolSetMenuGroupIcon.MAX_SIZE}。`
                }
            },
            required: [ 'menu_group_id', 'svg' ]
        }
    };
}
/*
##################################################
   Constructor
##################################################
*/
// chat … AiAssistantChat
constructor( chat ) {
    this.chat = chat;
}
/*
##################################################
   実行
##################################################
*/
async execute( toolUse ) {
    const input = toolUse?.arguments ?? toolUse?.input ?? {};
    const menuGroupId = String( input.menu_group_id ?? '').trim();
    const svg = String( input.svg ?? '').trim();
    const size = this.normalizeSize( input.size );

    if ( !menuGroupId ) return this.error( toolUse, 'menu_group_id is required');
    if ( !svg ) return this.error( toolUse, 'svg is required');

    // 待機中（思考中）インジケータが残っていれば消す
    this.chat.elements.chatList
        ?.querySelectorAll('.aiAssistantChatItemLoading')
        .forEach(( item ) => item.remove() );

    // SVG → PNG
    let png;
    try {
        png = await this.svgToPng( svg, size );
    } catch ( error ) {
        return this.error( toolUse, `Failed to convert the SVG to PNG. ${error.message} `
            + 'Check that the SVG is valid, and has xmlns and viewBox, and does not refer to external resources.');
    }

    // ユーザーに見せて確認する（チャット欄に画像とボタンを表示して回答を待つ）
    const ok = await this.confirmInChat( menuGroupId, png );

    if ( !ok ) {
        return {
            type: 'tool_result',
            tool_use_id: toolUse.id ?? '',
            content: 'cancelled: The user did not approve this icon, so nothing was registered. '
                + 'Ask the user what to change, or draw a new SVG.'
        };
    }

    // 登録
    try {
        await this.register( menuGroupId, png );
    } catch ( error ) {
        return this.error( toolUse, `Failed to register the icon. ${error?.message ?? ''}`.trim() );
    }
    return {
        type: 'tool_result',
        tool_use_id: toolUse.id ?? '',
        content: `Set the icon of menu group ${menuGroupId}. `
            + 'Note: a menu group is shown on the dashboard only when at least one menu is registered in it, '
            + 'so the icon will not appear there until a menu is added to the group. '
            + 'Do not tell the user that the icon is already displayed on the dashboard.'
    };
}
// 履歴復元時は何もしない
resume( _toolUse ) {}
/*
##################################################
   チャット欄での確認
##################################################
*/
// 変換したPNGと「設定する／キャンセル」ボタンをチャット欄に表示し、押されるまで待つ。
// 承認なら true、キャンセル・停止なら false を返す。
confirmInChat( menuGroupId, png ) {
    return new Promise(( resolve ) => {
        const chatList = this.chat.elements.chatList;
        if ( !chatList ) { resolve( false ); return; }

        const url = URL.createObjectURL( png );
        // 新規チャット／復元時に、他の画像プレビューと一緒に revoke される
        if ( !Array.isArray( this.chat._attachmentPreviewUrls ) ) this.chat._attachmentPreviewUrls = [];
        this.chat._attachmentPreviewUrls.push( url );

        const el = this.chat.createAssistantMessageElement('', false );
        const prevItem = chatList.lastElementChild;
        if ( prevItem?.classList.contains('aiAssistantChatAssistantMessage') ) {
            el.classList.add('aiAssistantChatAssistantMessageChain');
        }
        const inner = el.querySelector('.aiAssistantChatAssistantMessageInner');
        inner.classList.add('aiAssistantIconConfirm');

        const title = document.createElement('div');
        title.style.fontWeight = 'bold';
        title.textContent = getMessage.FTE14463;

        const preview = document.createElement('div');
        preview.style.cssText = 'text-align:center;margin:8px 0;'
            + 'background:repeating-conic-gradient(#ddd 0 25%,#fff 0 50%) 0 / 16px 16px;';
        const img = document.createElement('img');
        img.src = url;
        img.alt = '';
        img.style.cssText = 'width:128px;height:128px;';
        preview.append( img );

        const text = document.createElement('p');
        text.style.whiteSpace = 'pre-line';
        text.textContent = getMessage.FTE14464( menuGroupId );

        const buttons = document.createElement('div');
        buttons.style.cssText = 'display:flex;flex-wrap:wrap;gap:8px;';
        buttons.innerHTML = fn.html.iconButton('check', fn.escape( getMessage.FTE14465 ),
                'itaButton', { action: 'positive', type: 'iconConfirmOk'})
            + fn.html.iconButton('cross', fn.escape( getMessage.FTE10026 ),
                'itaButton', { action: 'normal', type: 'iconConfirmCancel'});

        inner.append( title, preview, text, buttons );

        const signal = this.chat._sendController?.signal;
        let done = false;
        const finish = ( approved, label ) => {
            if ( done ) return;
            done = true;
            signal?.removeEventListener?.('abort', onAbort );
            // ボタンを、選んだ結果の表示に置き換える（二重送信防止）
            const result = document.createElement('div');
            result.style.cssText = 'font-size:12px;opacity:.7;';
            result.textContent = label;
            buttons.replaceWith( result );
            resolve( approved );
        };
        const onAbort = () => finish( false, getMessage.FTE10026 );
        signal?.addEventListener?.('abort', onAbort, { once: true });
        if ( signal?.aborted ) { onAbort(); }

        buttons.addEventListener('click', ( e ) => {
            const button = e.target.closest('button');
            const type = button?.getAttribute('data-type');
            if ( type === 'iconConfirmOk') finish( true, getMessage.FTE14465 );
            else if ( type === 'iconConfirmCancel') finish( false, getMessage.FTE10026 );
        });

        chatList.append( el );
        setTimeout(() => { this.chat.scrollChatArea( el ); }, 100 );
    });
}
/*
##################################################
   内部処理
##################################################
*/
error( toolUse, message ) {
    return {
        type: 'tool_result',
        tool_use_id: toolUse?.id ?? '',
        is_error: true,
        content: message
    };
}
normalizeSize( value ) {
    const n = Math.round( Number( value ) );
    if ( !Number.isFinite( n ) || n <= 0 ) return AiAssistantToolSetMenuGroupIcon.DEFAULT_SIZE;
    return Math.min( n, AiAssistantToolSetMenuGroupIcon.MAX_SIZE );
}
// SVG文字列をPNG（Blob）に変換する。
// <img> 経由で読み込むため、SVG内のスクリプトや外部リソースは実行・読み込みされない。
svgToPng( svg, size ) {
    return new Promise(( resolve, reject ) => {
        if ( !/<svg[\s>]/i.test( svg ) ) {
            reject( new Error('The text is not an SVG.'));
            return;
        }
        const url = URL.createObjectURL( new Blob([ svg ], { type: 'image/svg+xml;charset=utf-8'}) );
        const img = new Image();
        img.onload = () => {
            URL.revokeObjectURL( url );
            const canvas = document.createElement('canvas');
            canvas.width = canvas.height = size;
            canvas.getContext('2d').drawImage( img, 0, 0, size, size );
            canvas.toBlob(( blob ) => {
                if ( blob ) resolve( blob ); else reject( new Error('Canvas export failed.'));
            }, 'image/png');
        };
        img.onerror = () => {
            URL.revokeObjectURL( url );
            reject( new Error('The SVG could not be loaded (syntax error or missing xmlns).'));
        };
        img.src = url;
    });
}
// 対象のメニューグループの現在の内容を取得して、アイコンだけ差し替えて更新する。
async register( menuGroupId, png ) {
    const menu = AiAssistantToolSetMenuGroupIcon.MENU;
    const rows = await fn.fetch(`/menu/${menu}/filter/?file=no`, null, 'POST', {
        menu_group_id: { NORMAL: menuGroupId },
        discard: { NORMAL: '0'}
    });
    const row = ( Array.isArray( rows )? rows: [] )
        .find(( r ) => String( r?.parameter?.menu_group_id ) === menuGroupId );
    if ( !row ) throw new Error(`Menu group ${menuGroupId} was not found.`);

    const fileName = `icon_${menuGroupId}.png`;
    const parameter = Object.assign({}, row.parameter, { menu_group_icon: fileName });
    const formData = new FormData();
    formData.append('0.menu_group_icon', new File([ png ], fileName, { type: 'image/png'}) );
    formData.append('json_parameters', fn.jsonStringify([{ type: 'Update', parameter: parameter }]) );

    try {
        await fn.xhr(`/menu/${menu}/maintenance/all/`, formData );
    } catch ( result ) {
        const message = ( fn.typeof( result ) === 'object' )? result.message: '';
        throw new Error( message || 'The request failed.');
    }
}
}

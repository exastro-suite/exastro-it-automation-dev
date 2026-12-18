////////////////////////////////////////////////////////////////////////////////////////////////////
//
//   Exastro IT Automation / ai_assistant_drawer.js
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

// すべてのメニュー画面から開けるAIアシスタント（メイン画面の右に並ぶパネル）。
// ・ヘッダー右端のボタンで開閉する。幅はドラッグで変えられる（localStorageに保存）。開くまではAIアシスタント一式（約10ファイル）を読み込まない。
// ・中身はAIアシスタントメニューと同じ3つのタブ（AiAssistantをそのまま使う）。
//   置き場所だけを AiAssistantEditor と同じ仕組み（option.elements など）で渡している。
// ・ITAはメニュー移動のたびにページ全体を読み込み直すため、開閉状態と会話IDを
//   sessionStorageへ控え、移動後に自動で開いて会話を復元する。
//
// 使い方（ui.jsのメニュー表示後に呼ぶ）
//   const drawer = new AiAssistantDrawer( info );
//   drawer.setup();
class AiAssistantDrawer {
/*
##################################################
   定数
##################################################
*/
// 開閉状態・会話IDの保存先（sessionStorage）
static get storageKey() {
    return 'aiAssistantDrawer';
}
// ドロワーの幅の保存先（localStorage。メニュー移動・再ログイン後も引き継ぐ）と、幅の範囲
static get widthKey() {
    return 'aiAssistantDrawerWidth';
}
static get defaultWidth() { return 520; }
static get minWidth() { return 320; }
// メイン画面に最低限残す幅
static get mainMinWidth() { return 360; }
// 会話履歴・学習事項の一覧のTableに付けるIDの接頭辞（他のAIアシスタントの一覧とぶつからないようにする）
static get tableIdPrefix() {
    return 'Drawer';
}
/*
##################################################
   Constructor
##################################################
*/
constructor( info ) {
    this.info = info;
    this.aa = null;
    this.isOpen = false;
    this.isLoading = false;
    this.$ = {};
}
/*
##################################################
   Setup
##################################################
*/
// 右上のボタンと、ドロワーの枠を作る。AIアシスタント本体は開くときに組み立てる。
setup() {
    const ad = this;

    // ユーザ情報（チャットの動作に必要。取れない場合は出さない）
    const userData = fn.storage.get('restUser', 'session');
    if ( !userData || !userData.user_id ) {
        window.console.warn('AI assistant drawer is not available. (user information cannot be found.)');
        return;
    }
    ad.user = userData;

    // 二重に作らない
    if ( document.getElementById('aiAssistantDrawer') ) return;

    const title = getMessage.FTE14022;
    const panelHtml = `
    <aside id="aiAssistantDrawer" class="aiAssistantDrawer" inert>
        <div class="aiAssistantDrawerResizer" title="${title}"></div>
        <div class="aiAssistantDrawerInner">
            <div class="aiAssistantDrawerBody">
                <div class="commonTab aiAssistantDrawerTab">
                    <div class="commonTabMenu">
                        <ul class="commonTabList">
                            <li class="commonTabItem" data-tab="container">${getMessage.FTE14022}</li>
                            <li class="commonTabItem" data-tab="conversations">${getMessage.FTE14023}</li>
                            <li class="commonTabItem" data-tab="lessons">${getMessage.FTE14024}</li>
                        </ul>
                    </div>
                    <div class="commonTabBody">
                        <div class="commonTabSection" data-tab="container"></div>
                        <div class="commonTabSection" data-tab="conversations"></div>
                        <div class="commonTabSection" data-tab="lessons"></div>
                    </div>
                </div>
            </div>
        </div>
    </aside>`;
    // ボタンはヘッダーの一番右（ワークスペース・ユーザ情報の右）。
    // ドロワーはメイン画面の右隣（メイン画面を縮めて並べる）。
    $('#header').append(`<div class="headerAiAssistant">
        <button id="aiAssistantDrawerButton" class="headerMenuButton aiAssistantDrawerButton popup" type="button" title="${getMessage.FTE14385}">
            ${fn.html.icon('sparkle')}
            <span class="aiAssistantDrawerButtonText">AIに相談</span>
        </button></div>`);
    $('#main').closest('.containerBody').append( panelHtml );

    ad.$.button = $('#aiAssistantDrawerButton');
    ad.$.drawer = $('#aiAssistantDrawer');
    ad.$.tab = ad.$.drawer.find('.aiAssistantDrawerTab');

    ad.setWidth( ad.loadWidth() );
    ad.setResizer();

    ad.$.button.on('click', () => {
        ad.$.button.removeClass('poyon');
        void ad.$.button.get(0).offsetWidth;
        ad.$.button.addClass('poyon');
        ( ad.isOpen )? ad.close(): ad.open();
    }).on('animationend', ( e ) => {
        if ( e.target !== ad.$.button.get(0) ) ad.$.button.removeClass('poyon');
    });

    // ウィンドウの幅が変わったときも、メイン画面が潰れないよう幅を収める
    window.addEventListener('resize', () => ad.setWidth( ad.width ) );

    // ページ移動・リロードの直前に、会話IDを控える（移動後に復元するため）
    window.addEventListener('pagehide', () => ad.saveState() );

    // 前のページで開いていた場合は、開いた状態に戻す
    if ( ad.loadState().open === true ) ad.open();
}
/*
##################################################
   幅の変更
##################################################
*/
loadWidth() {
    const width = Number( localStorage.getItem( AiAssistantDrawer.widthKey ) );
    return ( width > 0 )? width: AiAssistantDrawer.defaultWidth;
}
// 幅を範囲内に収めて反映する（メイン画面の最低幅を残す）
setWidth( width, save = false ) {
    const ad = this,
          max = Math.max( AiAssistantDrawer.minWidth, window.innerWidth - AiAssistantDrawer.mainMinWidth );
    ad.width = Math.round( Math.min( Math.max( width, AiAssistantDrawer.minWidth ), max ) );
    ad.$.drawer.css('flex-basis', `${ad.width}px`);
    if ( save ) {
        try { localStorage.setItem( AiAssistantDrawer.widthKey, String( ad.width ) ); } catch ( e ) { /* noop */ }
    }
}
// 左端のつまみのドラッグで幅を変える
setResizer() {
    const ad = this;
    ad.$.drawer.find('.aiAssistantDrawerResizer').on('pointerdown', function( e ){
        e.preventDefault();
        const handle = this;
        handle.setPointerCapture( e.pointerId );
        $('body').addClass('aiAssistantDrawerResizing');
        const move = ( ev ) => ad.setWidth( window.innerWidth - ev.clientX );
        const up = ( ev ) => {
            handle.releasePointerCapture( ev.pointerId );
            handle.removeEventListener('pointermove', move );
            handle.removeEventListener('pointerup', up );
            handle.removeEventListener('pointercancel', up );
            $('body').removeClass('aiAssistantDrawerResizing');
            ad.setWidth( ad.width, true );
        };
        handle.addEventListener('pointermove', move );
        handle.addEventListener('pointerup', up );
        handle.addEventListener('pointercancel', up );
    });
}
/*
##################################################
   状態の保存・復元
##################################################
*/
loadState() {
    try {
        return JSON.parse( sessionStorage.getItem( AiAssistantDrawer.storageKey ) || '{}') || {};
    } catch ( error ) {
        return {};
    }
}
saveState() {
    try {
        const chat = this.aa?.chat,
              state = this.loadState();
        state.open = this.isOpen;
        // 会話が始まっていれば、その会話IDを控える（まだ送信していない新規チャットは控えない）
        if ( this.aa ) {
            state.conversationId = chat?.llm?.conversationId ?? null;
            state.title = chat?.llm?.title ?? null;
        }
        sessionStorage.setItem( AiAssistantDrawer.storageKey, JSON.stringify( state ) );
    } catch ( error ) {
        window.console.warn('Failed to save the AI assistant drawer state.', error );
    }
}
/*
##################################################
   開閉
##################################################
*/
async open() {
    const ad = this;
    if ( ad.isLoading ) return;

    ad.isOpen = true;
    ad.$.drawer.addClass('open').prop('inert', false );
    ad.$.button.addClass('open');
    ad.setPopup( false );
    ad.saveState();

    // 組み立て済みなら表示するだけ
    if ( ad.aa ) return;

    ad.isLoading = true;
    ad.$.drawer.addClass('nowLoading');
    let failed = null;
    try {
        await AiAssistantDrawer.loadAssets();
        fn.commonTab( ad.$.tab );

        ad.aa = new AiAssistant( null, { user: ad.user }, {
            tableIdPrefix: AiAssistantDrawer.tableIdPrefix,
            getContext: () => ad.getContext(),
            // 幅が狭いため、チャットのボタンはアイコンのみ（説明はホバーで表示）
            compactButtons: true,
            elements: ad.tabElements(),
            onTabOpen: ( name, callback ) => ad.$.tab.find(`.commonTabItem[data-tab="${name}"]`).on('click', callback ),
            openTab: ( name ) => ad.$.tab.find(`.commonTabItem[data-tab="${name}"]`).trigger('click')
        });
        await ad.aa.setup();

        await ad.restoreConversation();
    } catch ( error ) {
        failed = error;
    }
    ad.$.drawer.removeClass('nowLoading');
    ad.isLoading = false;

    if ( failed ) {
        window.console.error( failed );
        // 中途半端に開いたままにしない（次に押したとき最初からやり直せるようにする）
        ad.aa?.destroy();
        ad.aa = null;
        ad.$.tab.find('.commonTabSection').empty();
        ad.close();
        const detail = fn.cv( failed?.message, '');
        await fn.alert( getMessage.FTE14022, getMessage.FTE14383
            + (( detail )? `<br>${fn.escape( detail, true )}`: '') );
    }
}
close() {
    const ad = this;
    ad.isOpen = false;
    // ドロワー内にフォーカスが残ったまま隠さない（フォーカスをヘッダーのボタンへ戻す）
    if ( ad.$.drawer.get(0).contains( document.activeElement ) ) ad.$.button.trigger('focus');
    ad.$.drawer.removeClass('open').prop('inert', true );
    ad.$.button.removeClass('open');
    ad.setPopup( true );
    ad.saveState();
}
// 開いている間はポップアップ（title）を出さない
setPopup( flag ) {
    const ad = this;
    if ( flag ) {
        ad.$.button.addClass('popup').attr('title', getMessage.FTE14385 );
    } else {
        // 表示中のポップアップを閉じてから外す
        ad.$.button.trigger('pointerleave').removeClass('popup').removeAttr('title');
        $('.popupBlock').remove();
    }
}
/*
##################################################
   開いているメニューの情報（LLMへ渡す文脈）
##################################################
*/
// メニューの基本情報と項目（カラム）の定義を、LLMへ渡すテキストにする。
// 行のデータ（パラメータの値など）は含めない。
getContext() {
    const info = this.info,
          menu = info?.menu_info;
    // ダッシュボード（メニュー情報を持たず、widget を持つ）
    if ( !menu ) return ( info?.widget )? this.getDashboardContext(): '';

    const val = ( v ) => String( v ?? '').replace(/\s+/g, ' ').trim(),
          cut = ( v, n ) => { const t = val( v ); return ( t.length > n )? `${t.slice( 0, n )}…`: t; };
    const privilegeText = { '0': 'maintain (view/register/update/discard)', '1': 'edit (view/register/update)', '2': 'view only'};
    const lines = [
        '[Context: the user is looking at the following menu of Exastro IT Automation right now.',
        'Expressions such as "this menu", "this screen" or "here" refer to this menu.',
        'Answer from this information first, and use tools only when it is not enough.',
        'Row data on the screen is not included.]',
        `- Menu group: ${val( menu.menu_group_name )}`,
        `- Menu: ${val( menu.menu_name )} (rest name: ${val( new URLSearchParams( location.search ).get("menu") )})`,
        `- Menu description: ${cut( menu.menu_info, 500 ) || '(none registered; do not guess the purpose from the name alone)'}`,
        `- Sheet type: ${val( menu.sheet_type )}`,
        `- Privilege: ${privilegeText[ menu.privilege ] ?? val( menu.privilege )}`,
        `- Row operations allowed by the menu: insert=${menu.row_insert_flag === '1'}, update=${menu.row_update_flag === '1'}`,
        `- URL: ${location.pathname}${location.search}`
    ];
    // シートタイプごとの open_menu の注記（filter が使えない独自画面など）
    if ( typeof AiAssistantToolOpenMenu !== 'undefined') {
        const note = AiAssistantToolOpenMenu.contextNote( menu.sheet_type );
        if ( note ) lines.push(`- ${note}`);
    }

    // 項目の定義（表示順）。多すぎる場合はトークンを抑えるため打ち切る
    const maxColumns = 150,
          columns = Object.values( info.column_info ?? {}).sort(( a, b ) => Number( a.column_disp_seq ) - Number( b.column_disp_seq ) );
    if ( columns.length ) {
        lines.push('- Columns (name | rest name | type | flags | group | description):');
        for ( const c of columns.slice( 0, maxColumns ) ) {
            const flags = [];
            if ( c.required_item === '1') flags.push('required');
            if ( c.unique_item === '1') flags.push('unique');
            if ( c.input_item === '0') flags.push('not-input');
            if ( c.initial_value ) flags.push(`default=${cut( c.initial_value, 40 )}`);
            if ( c.ref_table_name ) flags.push(`ref=${val( c.ref_table_name )}`);
            lines.push(`  - ${cut( c.column_name, 60 )} | ${val( c.column_name_rest )} | ${val( c.column_type )} | ${flags.join(',')} | ${cut( c.column_group_name, 60 )} | ${cut( c.description, 120 )}`);
        }
        if ( columns.length > maxColumns ) lines.push(`  - ... (${columns.length - maxColumns} more columns omitted)`);
    }
    return lines.join('\n');
}
// ダッシュボードの説明と、配置されている Widget を、LLMへ渡すテキストにする。
// 詳細な使い方は RAG（search-docs）に任せる。RAG の埋め込みモデルは英語中心で、
// 日本語のクエリでは該当文書に届かないため、検索に使う英語のクエリを明示する。
getDashboardContext() {
    // Widget 名は画面表示と同じ多言語メッセージを使う（日本語UIなら日本語名で案内させるため）
    const widgetInfo = {
        0: [ getMessage.FTE08001, 'panels of the installed menu groups (cannot be deleted)'],
        1: [ getMessage.FTE08009, 'a user-made set of menu groups, separate from the main menu'],
        10: [ getMessage.FTE08011, 'a user-made list of links'],
        100: [ getMessage.FTE08018, 'pie chart of the number of Movements per orchestrator'],
        101: [ getMessage.FTE08020, 'pie chart of Conductor executions by status'],
        102: [ getMessage.FTE08023, 'pie chart of Conductor executions by result status'],
        200: [ getMessage.FTE08026, 'daily bar chart of Conductor execution history'],
        300: [ getMessage.FTE08030, 'Conductors in the "not executed (reserved)" status'],
        500: [ getMessage.FTE08040, 'a pasted image']
    },
    widgetText = Object.values( widgetInfo ).map( ([ name, desc ]) => `${name}: ${desc}`);
    // Widget が未保存の場合は初期配置（メニューグループ・Movement・作業状況・作業結果・作業履歴）
    const defaultIds = [ 0, 100, 101, 102, 200 ],
          saved = Object.values( this.info?.widget ?? {}),
          ids = saved.length? saved.map( w => Number( w.widget_id ) ): defaultIds,
          shown = saved.length? saved.filter( w => w.display !== 'hide'): saved,
          lines = [
            '[Context: the user is looking at the Dashboard (main menu / top page) of Exastro IT Automation right now.',
            'Expressions such as "this screen", "here" or "the dashboard" refer to this page.',
            'The Dashboard is not a menu: it has no records or columns. It shows Widgets whose content and layout',
            'each user can customize (add / edit / delete / move, reset to default) in edit mode.',
            'Always call each Widget by the exact name listed below (the name shown on the screen), and never translate or rename it.',
            'The numbers and charts shown on the screen are not included.',
            'For usage details (editing, Widget settings), call the search-docs tool with the ENGLISH query',
            '"dashboard widget configuration" (the document index is English; Japanese queries do not find it),',
            'and read manual/manuals/it_automation_base/dashboard.md with get-document if needed.]',
            `- URL: ${location.pathname}${location.search}`,
            `- Widgets available: ${widgetText.join('; ')}`,
            `- Widgets placed by this user${saved.length? '': ' (default layout, not customized)'}: `
              + ( ids.map( id => widgetInfo[ id ]?.[0] ).filter( Boolean ).join(', ') || '(none)')
          ];
    if ( saved.length && shown.length !== saved.length ) {
        lines.push(`- ${saved.length - shown.length} placed Widget(s) are set to hidden.`);
    }
    return lines.join('\n');
}
/*
##################################################
   会話の復元
##################################################
*/
// 前のページで続けていた会話を、チャットへ復元する。
// 実行中だった会話はチャット側の自動再開（_tryAutoResume）が先に復元するため、
// 新規チャットのままの場合だけ行う。
async restoreConversation() {
    const ad = this,
          chat = ad.aa?.chat,
          state = ad.loadState();
    if ( !chat || chat.newChat !== true || !state.conversationId ) return;

    try {
        const history = await AiAssistantLlm.fetchHistory( state.conversationId );
        await chat.resumeChat( history, state.conversationId, state.title ?? null );
    } catch ( error ) {
        // 復元できなくても使える（新規チャットのまま）。削除された会話などで起きる。
        window.console.warn('Failed to restore the conversation.', error );
        state.conversationId = null;
        try { sessionStorage.setItem( AiAssistantDrawer.storageKey, JSON.stringify( state ) ); } catch ( e ) { /* noop */ }
    }
}
// 3つのタブの中身を入れる要素（AiAssistantのoption.elementsへ渡すもの）
tabElements() {
    const select = ( name ) => this.$.tab.find(`.commonTabSection[data-tab="${name}"]`).get(0);
    return {
        chat: select('container'),
        conversations: select('conversations'),
        lessons: select('lessons')
    };
}
/*
##################################################
   AIアシスタント一式の読み込み
##################################################
*/
// 読み込むファイルはファイル編集画面のAIアシスタントと同じ（AiAssistantEditor.assets）。
// すでに読み込み済み（クラスがある）なら何もしない。
static loadAssets() {
    if ( typeof AiAssistant === 'function') return Promise.resolve();

    if ( !AiAssistantDrawer._loadAssets ) {
        AiAssistantDrawer._loadAssets = fn.loadAssets( AiAssistantEditor.assets ).catch(( error ) => {
            AiAssistantDrawer._loadAssets = null;
            throw error;
        });
    }
    return AiAssistantDrawer._loadAssets;
}
}

////////////////////////////////////////////////////////////////////////////////////////////////////
//
//   Exastro IT Automation / ai_assistant_compare_table.js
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

// チャット欄に表を表示する画面専用ツール（show_compare・show_parameter_collection）の共通処理。
// 表のスタイルは ai_assistant.css の .aiAssistantChatCompareInner 配下で共通。
class AiAssistantCompareTable {
/*
##################################################
   長い値の省略・展開
##################################################
*/
// 長い値（折り返して行数の上限を超え、省略されているセル）に印を付ける。
// 印の付いたセルはクリックで全文の展開／省略を切り替えられ、ツールチップにも全文を出す。
// 表示後でないと省略されているか判定できないため、DOMへ追加した後に呼ぶ。
static markClamped( el ) {
    el.querySelectorAll('.comparaResultBlock').forEach(( block ) => {
        block.querySelectorAll('.tBodyTd .ci').forEach(( ci ) => {
            if ( ci.scrollHeight > ci.clientHeight + 1 ) {
                ci.classList.add('aiAssistantChatCompareClamped');
                ci.title = ci.textContent;
            }
        });
        if ( block._clampEvent ) return;
        block._clampEvent = true;
        block.addEventListener('click', ( event ) => {
            const ci = event.target.closest('.aiAssistantChatCompareClamped');
            if ( ci ) ci.classList.toggle('aiAssistantChatCompareExpanded');
        });
    });
}
/*
##################################################
   グループ見出しの固定位置
##################################################
*/
// グループ名（上段の見出し）は、横スクロールしても見えるよう左に寄せて固定される（common.css の .tHeadGroup .ci）。
// 左端には固定された項目名の列があるため、その幅（＋隙間6px）の分だけ内側で止める。表ごとに幅が違う。
static fitGroupHeadSticky( el ) {
    el.querySelectorAll('.comparaResultBlock').forEach(( block ) => {
        const itemHead = block.querySelector('.aiAssistantChatCompareItemHead');
        if ( itemHead ) block.style.setProperty('--aiAssistantChatCompareStickyLeft', `${itemHead.offsetWidth + 6}px`);
    });
}
/*
##################################################
   吹き出しの幅
##################################################
*/
// 吹き出しの幅を、いちばん広い表の幅（内容物）に合わせる。ただし最大はチャット欄の幅まで。
// チャットの内容は最大幅（1024px）で中央寄せされているため、表がそれより広いときだけ、
// 余裕があるときは左右に均等に、余裕がないときは左端を他の吹き出しに揃えて右にだけ、はみ出させる（負の余白）。
// チャット欄の幅が変わったときも追従する。
static FULL_WIDTH_MARGIN = 16;
// 左側の余裕（チャット欄の左端から16px内側までの距離）がこの値未満なら「余裕なし」とみなし、左端を揃える
static LEFT_ALIGN_THRESHOLD = 24;
static fitFullWidth( el ) {
    const pane = el.closest('.aiAssistantChatContainer')?.parentElement;
    const inner = el.querySelector('.aiAssistantChatCompareInner');
    const tables = Array.from( el.querySelectorAll('table') );
    if ( !pane || !inner || !tables.length ) return;
    const fit = () => {
        if ( !el.isConnected ) {
            el._fullWidthObserver?.disconnect();
            return;
        }
        // 一度余白を戻して、本来の位置・幅から測り直す
        el.style.marginLeft = '';
        el.style.marginRight = '';
        const margin = AiAssistantCompareTable.FULL_WIDTH_MARGIN,
              paneRect = pane.getBoundingClientRect(),
              elRect = el.getBoundingClientRect(),
              icon = el.querySelector('.aiAssistantChatAssistantMessageIcon'),
              elStyle = getComputedStyle( el ),
              innerStyle = getComputedStyle( inner );
        // 吹き出しに必要な幅 ＝ アイコン（＋間隔） ＋ 吹き出しの余白・枠線 ＋ 表の幅
        const iconWidth = ( icon? icon.offsetWidth: 0 ) + ( parseFloat( elStyle.columnGap ) || 0 ),
              innerExtra = parseFloat( innerStyle.paddingLeft ) + parseFloat( innerStyle.paddingRight )
                         + parseFloat( innerStyle.borderLeftWidth ) + parseFloat( innerStyle.borderRightWidth );
        // 表を包む枠（commonBody）の罫線・余白の分も足す。足りないと、余裕があっても横スクロールバーが出る
        const body = el.querySelector('.commonBody'),
              bodyStyle = body? getComputedStyle( body ): null,
              bodyExtra = bodyStyle? parseFloat( bodyStyle.paddingLeft ) + parseFloat( bodyStyle.paddingRight )
                                    + parseFloat( bodyStyle.borderLeftWidth ) + parseFloat( bodyStyle.borderRightWidth ): 0;
        const tableWidth = Math.max( ...tables.map(( table ) => table.offsetWidth ) );
        const needed = iconWidth + innerExtra + bodyExtra + tableWidth + 1;
        // チャット欄の幅（スクロールバーを除く）から左右の余白を引いた、使える最大幅
        const paneLeft = paneRect.left + pane.clientLeft,
              paneRight = paneLeft + pane.clientWidth,
              available = pane.clientWidth - margin * 2;
        // 表が収まる幅まで、収まらなければ使える最大幅まで広げる
        const extra = Math.max( 0, Math.min( needed, available ) - elRect.width );
        if ( extra <= 0 ) return;

        const leftRoom = Math.max( 0, elRect.left - paneLeft - margin ),
              rightRoom = Math.max( 0, paneRight - elRect.right - margin );
        if ( leftRoom < AiAssistantCompareTable.LEFT_ALIGN_THRESHOLD ) {
            // 左に余裕がない（チャット欄が狭い）：左端は他の吹き出し（オレンジの線）に揃え、右にだけ広げる
            el.style.marginRight = `-${Math.min( extra, rightRoom )}px`;
        } else {
            // 左右に余裕がある：左右に均等に広げる（片側が足りなければもう片側に回す）
            let left = Math.min( leftRoom, extra / 2 ),
                right = Math.min( rightRoom, extra - left );
            left = Math.min( leftRoom, extra - right );
            el.style.marginLeft = `-${left}px`;
            el.style.marginRight = `-${right}px`;
        }
    };
    fit();
    if ( typeof ResizeObserver === 'function') {
        el._fullWidthObserver?.disconnect();
        el._fullWidthObserver = new ResizeObserver( fit );
        el._fullWidthObserver.observe( pane );
    }
}
/*
##################################################
   ファイル項目（ダウンロード・プレビュー）
##################################################
*/
// ファイル項目の値のHTML（ファイル名のリンク＋プレビューボタン）。元のパラメータ集（table.js）と同じ見た目。
// file … { menu: メニューREST名, uuid: ファイルを持つレコードのuuid, column: 項目REST名 }
static fileHtml( name, file ) {
    const attrs = `data-menu="${fn.escape( file.menu )}" data-id="${fn.escape( file.uuid )}" data-rest="${fn.escape( file.column )}"`;
    return `<a href="#" class="tableViewDownload" ${attrs}>${fn.escape( name )}</a>`
        + `<button type="button" class="button filePreview" title="${getMessage.FTE00176}">${fn.html.icon('search')}</button>`;
}
// ファイル項目のリンク（ダウンロード）とプレビューボタンの動作。元のパラメータ集（table.js）と同じ流れ：
// ファイルは押されたときに /menu/{メニューREST名}/{uuid}/{項目REST名}/file/ から取得する。
static fileEndPoint( target ) {
    const part = ( name ) => encodeURIComponent( target.getAttribute( name ) ?? '');
    return `/menu/${part('data-menu')}/${part('data-id')}/${part('data-rest')}/file/`;
}
static fileErrorAlert( error ) {
    if ( error === 'break') return;
    console.error( error );
    // バックエンドからの詳細なエラーメッセージを優先して表示
    alert(( error && error.message )? error.message: getMessage.FTE00179 );
}
static bindFileEvents( el ) {
    el.querySelectorAll('.comparaResultBlock').forEach(( block ) => {
        if ( block._fileEvent ) return;
        block._fileEvent = true;
        block.addEventListener('click', async ( event ) => {
            // ダウンロード
            const link = event.target.closest('a.tableViewDownload');
            if ( link ) {
                event.preventDefault();
                if ( link.classList.contains('nowDownload') ) return;
                link.classList.add('nowDownload');
                try {
                    const file = await fn.getFile( AiAssistantCompareTable.fileEndPoint( link ), 'GET', null, { title: getMessage.FTE00185, authorityErrMove: false });
                    fn.download('file', file, link.textContent );
                } catch ( error ) {
                    AiAssistantCompareTable.fileErrorAlert( error );
                }
                link.classList.remove('nowDownload');
                return;
            }
            // プレビュー（直前のリンクがファイル名）
            const button = event.target.closest('button.filePreview');
            if ( button ) {
                const a = button.previousElementSibling;
                if ( !a || button.disabled ) return;
                const fileName = a.textContent,
                      endPoint = AiAssistantCompareTable.fileEndPoint( a );
                button.disabled = true;
                try {
                    // 対応していない形式は取得せず、ファイル名だけのプレビュー（ダウンロード可）を開く
                    const file = ( fn.fileTypeCheck( fileName ) !== 'unsupported')?
                        await fn.getFile( endPoint, 'GET', null, { authorityErrMove: false }): '';
                    await fn.fileEditor( file, fileName, 'preview', { endPoint } );
                } catch ( error ) {
                    AiAssistantCompareTable.fileErrorAlert( error );
                }
                button.disabled = false;
            }
        });
    });
}
/*
##################################################
   PDF・Excelのダウンロード
##################################################
*/
// 見出しに並べる PDFダウンロード／Excelダウンロードのボタンを、見出し要素の末尾へ追加する。
// display_html のPDFボタンと同じ itaButton。
static appendMenuButtons( header ) {
    header.insertAdjacentHTML('beforeend', fn.html.button(
        fn.html.icon('download') + '<span class="aiAssistantChatParamSetMenuLabel">PDF</span>',
        'itaButton aiAssistantChatParamSetMenuButton',
        { action: 'default', title: getMessage.FTE14106, menu: 'pdf' }
    ));
    header.insertAdjacentHTML('beforeend', fn.html.button(
        fn.html.icon('download') + '<span class="aiAssistantChatParamSetMenuLabel">Excel</span>',
        'itaButton aiAssistantChatParamSetMenuButton',
        { action: 'default', title: getMessage.FTE11049, menu: 'excel' }
    ));
}
// 見出しのボタンの動作。PDFは、ブラウザの印刷（PDFに保存）に掛ける。
// outputExcel … Excelを出力する関数（async）
static bindMenuEvents( el, outputExcel ) {
    el.querySelector('.aiAssistantChatCompareHeader').addEventListener('click', async ( event ) => {
        const button = event.target.closest('.aiAssistantChatParamSetMenuButton');
        if ( !button || button.disabled ) return;
        if ( button.dataset.menu === 'pdf') {
            AiAssistantCompareTable.print( el );
        } else if ( button.dataset.menu === 'excel') {
            button.disabled = true;
            try {
                await outputExcel();
            } catch ( error ) {
                // 'break' は、ユーザーが取得を取りやめた場合（通知しない）。サーバーからの詳細なエラーメッセージがあれば優先して表示する
                if ( error !== 'break') {
                    console.error( error );
                    alert(( typeof error?.message === 'string')? error.message: getMessage.FTE11050 );
                }
            }
            button.disabled = false;
        }
    });
}
// プリント：吹き出しを複製して body 直下に置き、それだけを印刷する（CSSの @media print ではなく body のクラスで切り替える）。
static print( el ) {
    const body = document.body,
          darkmode = body.classList.contains('darkmode'),
          thema = document.getElementById('thema'),
          themaHref = thema?.getAttribute('href');
    const area = document.createElement('div');
    area.className = 'aiAssistantChatParamSetPrintArea';
    const clone = el.cloneNode( true );
    clone.style.marginLeft = clone.style.marginRight = '';
    area.append( clone );
    body.append( area );
    // ダークモードは一旦解除する（元のパラメータ集画面と同じ）
    if ( darkmode ) {
        body.classList.remove('darkmode');
        thema?.setAttribute('href', '');
    }
    body.classList.add('aiAssistantChatParamSetPrinting');
    document.documentElement.classList.add('aiAssistantChatParamSetPrinting');
    // 用紙はA4縦・余白0で固定し、複製した吹き出しの外側に余白を持たせて、ページの左上から出力する。
    // （用紙より小さいサイズを @page に指定すると、印刷先によっては用紙の中央に寄せられてしまうため、
    //   表の大きさに合わせた用紙サイズは使わない。）表が用紙の幅に収まらないときは、幅に収まるよう縮小する。
    const pageStyle = document.createElement('style');
    const margin = 16,
          paperWidth = 794;   // A4縦の幅（96dpiで約794px）
    area.style.width = 'max-content';
    area.style.padding = `${margin}px`;
    const areaWidth = Math.ceil( area.getBoundingClientRect().width );
    if ( areaWidth > paperWidth ) area.style.zoom = String( paperWidth / areaWidth );
    pageStyle.textContent = '@page { size: A4 portrait; margin: 0; }';
    document.head.append( pageStyle );
    try {
        window.print();
    } finally {
        pageStyle.remove();
        body.classList.remove('aiAssistantChatParamSetPrinting');
        document.documentElement.classList.remove('aiAssistantChatParamSetPrinting');
        if ( darkmode ) {
            body.classList.add('darkmode');
            thema?.setAttribute('href', themaHref );
        }
        area.remove();
    }
}
// ExcelJS を（未読込なら）読み込んで、新しいワークブックを返す。
static async createWorkbook() {
    if ( typeof ExcelJS === 'undefined') {
        await fn.loadAssets([{ type: 'js', url: '/_/ita/lib/exceljs/exceljs.js'}]);
    }
    return new ExcelJS.Workbook();
}
// セルの見た目（配色は元のパラメータ集画面に合わせる）
static styleExcelCell( cell, color, bgColor, horizontal ) {
    cell.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FF' + bgColor } };
    cell.font = { color: { argb: 'FF' + color }, size: 9 };
    cell.alignment = { vertical: 'middle', horizontal: horizontal, wrapText: true };
    cell.border = { top: { style: 'thin'}, left: { style: 'thin'}, bottom: { style: 'thin'}, right: { style: 'thin'} };
}
// ワークブックをダウンロードする。ファイル名は「{名前}_{日時}」（拡張子はダウンロード処理が付ける）。
static async downloadWorkbook( workbook, name ) {
    const buffer = await workbook.xlsx.writeBuffer();
    await fn.download('exceljs', buffer, name + fn.date( new Date(), 'yyyyMMdd_HHmmss'));
}
/*
##################################################
   値のバッジ
##################################################
*/
// 空文字の値を表す破線枠の「空文字」バッジ（値なしや文字列の "-"・"null" と見分けられるようにする）
static emptyBadgeHtml() {
    return `<span class="aiAssistantChatCompareBadgeValue aiAssistantChatCompareEmpty">${getMessage.FTE14469}</span>`;
}
}

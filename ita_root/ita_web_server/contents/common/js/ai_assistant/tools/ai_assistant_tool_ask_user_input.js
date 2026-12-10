////////////////////////////////////////////////////////////////////////////////////////////////////
//
//   Exastro IT Automation / ai_assistant_tool_ask_user_input.js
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

// 画面専用ツール「ask_user_input」（ユーザーへの入力フォーム表示）。
//
// ・複数の項目（テキスト・日時・ラジオ選択・候補つき入力）を1つのフォームにまとめて入力してもらう。
//   例：オペレーション作成時の「オペレーション名」と「実施予定日時」を一度に聞く。
// ・ask_user_choice と同じく即座に結果を返さない。フォームを表示して制御をユーザーへ戻し、
//   送信された内容を次の送信時に tool_result として返す（AiAssistantChat.sendMessage）。
//   回答待ちの保留状態（pendingChoiceToolId 等）・履歴復元は ask_user_choice と共通の仕組みを使う。
// ・フォームの要素には aiAssistantChatUserChoice クラスを付け、選択肢ボタンと同じく
//   「常に末尾に表示し、次の発言で取り除く」扱いにする。
class AiAssistantToolAskUserInput {
/*
##################################################
   ツール定義
##################################################
*/
static get toolName() {
    return 'ask_user_input';
}
// 項目の種類
static get fieldTypes() {
    return [ 'text', 'datetime', 'select', 'choice_or_input' ];
}
// LLMへ渡すツール定義（MCPのtools/listと同じ形式。inputSchemaはLLM層でinput_schemaへ変換される）
static get definition() {
    return {
        name: AiAssistantToolAskUserInput.toolName,
        description: 'ユーザーに入力フォームを表示し、複数の項目（名前・日時・選択など）をまとめて入力してもらうためのツール。'
            + '送信された各項目の値が結果として返る。'
            + '\n【使い方のルール】'
            + '\n・作成や実行に必要な値（例：オペレーション名と実施予定日時）をユーザーに聞くときは、'
            + 'テキストで質問せずこのツールを使い、必要な項目をすべて fields に並べて1回だけ呼び出すこと。'
            + '\n・最重要: 項目ごとにこのツールを分けて呼び出してはいけない。'
            + '1項目ずつ順番に聞くのは誤りで、まだ聞いていない必要な値はすべて同じフォームの fields に含めること。'
            + '（悪い例：オペレーション名だけのフォームを出し、回答後に実施予定日時だけのフォームを出す。'
            + '良い例：オペレーション名と実施予定日時の2項目を持つフォームを1回だけ出す。）'
            + '\n・各項目の候補（options）も同じ呼び出しの中で項目ごとに指定できるため、候補を出したいことは分ける理由にならない。'
            + '\n・ask_user_choice の「1つずつ確認する」ルールはこのツールには当てはまらない。'
            + '\n・前の回答によって次に聞く項目や候補が変わる場合に限り、複数回に分けてよい。'
            + '\n・項目の種類（type）：'
            + '\n  text … 自由記述の文字列。'
            + '\n  datetime … 日時（日時ピッカーで入力。値は YYYY/MM/DD HH:mm 形式で返る）。'
            + '\n  select … options の候補から1つだけ選ぶ（ラジオボタン）。'
            + '\n  choice_or_input … options の候補から選ぶか、「その他」を選んで自由に入力する。'
            + '入力欄の種類は inputType（text / datetime）で指定する。'
            + '\n・候補を提案できる項目（日時の目安、名前の案など）は choice_or_input にして options に候補を入れるとよい。'
            + '\n・ask_user_choice を使ってよいのは、「はい/いいえ」の同意確認、または他に聞くことが何もない単独の選択だけ。'
            + '\n・最重要: 選択（実行方式など）と入力（名前・日時など）の両方が必要なときは、ask_user_choice と ask_user_input に分けず、'
            + 'select や choice_or_input の項目として、このツールの1つのフォームにまとめること。'
            + '（悪い例：実行方式を ask_user_choice で聞き、回答後に名前だけの ask_user_input を出す。'
            + '良い例：実行方式（select）と名前（choice_or_input）を持つフォームを1回だけ出す。）'
            + '\n・1項目だけでも、候補を示しつつ自由入力も許したい場合は ask_user_choice ではなく、'
            + 'choice_or_input の項目1つのフォームにすること。'
            + '\n・質問文や説明は message に入れ、テキスト応答で同じ内容を重ねて書かないこと。'
            + '\n・結果には各項目の値と、候補から選んだか自由に入力したかが含まれる。'
            + 'ユーザーがフォームを使わず入力欄に直接記入した場合は、その文章が返る。',
        inputSchema: {
            type: 'object',
            properties: {
                message: {
                    type: 'string',
                    description: 'フォームの上に表示する質問文・説明。'
                },
                fields: {
                    type: 'array',
                    description: '入力してもらう項目の一覧（1件以上）。今回必要な値はすべてここに並べること。',
                    items: {
                        type: 'object',
                        properties: {
                            name: {
                                type: 'string',
                                description: '項目の識別名（英数字。結果のキーになる）。'
                            },
                            label: {
                                type: 'string',
                                description: '画面に表示する項目名。'
                            },
                            type: {
                                type: 'string',
                                enum: AiAssistantToolAskUserInput.fieldTypes,
                                description: '項目の種類。省略時は text。'
                            },
                            inputType: {
                                type: 'string',
                                enum: [ 'text', 'datetime' ],
                                description: 'choice_or_input の自由入力欄の種類。省略時は text。'
                            },
                            options: {
                                type: 'array',
                                description: 'select / choice_or_input の候補。'
                                    + 'value は結果として返す値（省略時は label と同じ）。'
                                    + '日時の候補は value に YYYY/MM/DD HH:mm 形式の具体的な日時を入れるとよい。',
                                items: {
                                    type: 'object',
                                    properties: {
                                        label: {
                                            type: 'string',
                                            description: '画面に表示する候補の文言。'
                                        },
                                        value: {
                                            type: 'string',
                                            description: '結果として返す値。'
                                        }
                                    },
                                    required: [ 'label' ]
                                }
                            },
                            allowCustom: {
                                type: 'boolean',
                                description: 'choice_or_input で「その他（自由入力）」を出すか。省略時は true。'
                            },
                            required: {
                                type: 'boolean',
                                description: '必須項目なら true。省略時は false。'
                            },
                            default: {
                                type: 'string',
                                description: '初期値（text / datetime は入力欄の初期値、select / choice_or_input は初期選択する候補の値）。'
                            },
                            placeholder: {
                                type: 'string',
                                description: '入力欄に薄く表示する入力例。'
                            },
                            description: {
                                type: 'string',
                                description: '項目の補足説明。'
                            }
                        },
                        required: [ 'name', 'label' ]
                    },
                    minItems: 1
                }
            },
            required: [ 'message', 'fields' ]
        }
    };
}
/*
##################################################
   Constructor
##################################################
*/
// chat … AiAssistantChat（画面の描画・状態管理はチャット側に委ねる）
constructor( chat ) {
    this.chat = chat;
    // フォームごとの連番（ラジオの name 属性や label の for を一意にするため）
    this.formCounter = 0;
}
/*
##################################################
   実行（フォームの表示）
##################################################
*/
// 質問文をアシスタントメッセージとして表示し、入力フォームを追加する。
// tool_result はこの場では返さない（ユーザーの回答を次の送信で tool_result として返す）ため、
// 戻り値は null。
execute( toolUse ) {
    const input = this.getInput( toolUse );
    const message = this.getMessageText( input );

    if ( message ) {
        this.chat.updateChat({ role: 'assistant', text: message });
    }

    // 次のユーザ入力を、この tool_use に対する tool_result として返せるように保持する。
    // 項目が取り出せずフォームを出せない場合も、tool_use を未応答のままにはできないため
    // 必ず設定して、次のユーザ入力（自由記述）を tool_result として返せるようにする。
    if ( toolUse.id ) {
        this.chat.pendingChoiceToolId = toolUse.id;
        this.chat.pendingExtraChoiceToolIds = Array.isArray( toolUse._extraIds ) ? toolUse._extraIds : [];
        this.chat.pendingChoiceContext = this.buildContext( input );
    }

    this.showForm( input );
    return null;
}
/*
##################################################
   履歴からの復元
##################################################
*/
// 未回答のまま残っているフォームを再表示する（履歴からの再開・フォームまでの巻き戻し時）。
// 回答待ちの保留状態（pendingChoiceToolId 等）は呼び出し側（restorePendingChoice）が設定する。
resumePending( toolUse ) {
    this.showForm( this.getInput( toolUse ) );
}
// 質問文は tool_use の input に入っており、textブロックとしては履歴に残らないため、
// ライブ表示（execute）と同様にアシスタントメッセージとして復元する。
resume( toolUse, block ) {
    const message = this.getMessageText( this.getInput( toolUse ) );
    if ( message ) {
        this.chat.updateChat({ role: 'assistant', text: message, timestamp: block?._timestamp }, false );
    }
}
/*
##################################################
   入力内容の正規化
##################################################
*/
getInput( toolUse ) {
    const input = toolUse?.arguments ?? toolUse?.input ?? {};
    return ( input !== null && typeof input === 'object') ? input : {};
}
getMessageText( input ) {
    if ( typeof input?.message === 'string') return input.message;
    // モデルが ask_user_choice と取り違えて question に入れた場合も救済する
    if ( typeof input?.question === 'string') return input.question;
    return '';
}
// fields を配列に正規化する（モデルのフォーマット崩れで JSON 文字列になっている場合も救済する）
coerceArray( raw ) {
    if ( Array.isArray( raw ) ) return raw;
    if ( typeof raw !== 'string') return [];
    const start = raw.indexOf('[');
    const end = raw.lastIndexOf(']');
    if ( start === -1 || end === -1 || end <= start ) return [];
    try {
        const parsed = JSON.parse( raw.slice( start, end + 1 ) );
        return Array.isArray( parsed ) ? parsed : [];
    } catch ( error ) {
        console.warn('ask_user_input: 配列のパースに失敗しました', error, raw );
        return [];
    }
}
// 候補の1件を { label, value } 形式に正規化する
normalizeOption( opt ) {
    if ( opt !== null && typeof opt === 'object') {
        const label = String( opt.label ?? opt.value ?? '');
        const value = ( opt.value !== undefined && opt.value !== null && opt.value !== '') ? String( opt.value ) : label;
        return { label, value };
    }
    const label = String( opt ?? '');
    return { label, value: label };
}
// 項目の1件を正規化する（不正な項目は null）
normalizeField( raw, index ) {
    if ( raw === null || typeof raw !== 'object') return null;
    const label = String( raw.label ?? raw.name ?? '').trim();
    if ( label === '') return null;
    const name = String( raw.name ?? '').trim() || `field${ index + 1 }`;
    const options = this.coerceArray( raw.options )
        .map(( opt ) => this.normalizeOption( opt ) )
        .filter(( opt ) => opt.label !== '');
    let type = AiAssistantToolAskUserInput.fieldTypes.includes( raw.type ) ? raw.type : 'text';
    // 候補が無い選択系の項目は、入力欄だけの項目として扱う
    if ( type === 'select' && !options.length ) type = 'text';
    if ( type === 'choice_or_input' && !options.length ) type = ( raw.inputType === 'datetime') ? 'datetime' : 'text';
    return {
        name,
        label,
        type,
        inputType: ( raw.inputType === 'datetime') ? 'datetime' : 'text',
        options,
        allowCustom: ( raw.allowCustom !== false ),
        required: ( raw.required === true ),
        default: ( raw.default !== undefined && raw.default !== null ) ? String( raw.default ) : '',
        placeholder: typeof raw.placeholder === 'string' ? raw.placeholder : '',
        description: typeof raw.description === 'string' ? raw.description : ''
    };
}
extractFields( input ) {
    return this.coerceArray( input?.fields )
        .map(( field, index ) => this.normalizeField( field, index ) )
        .filter( Boolean );
}
// 回答時に LLM へ添える内容（テキスト送信へのフォールバック用）。
// labels は ask_user_choice の吹き出し表示用のため空にしておく（フォームでは一覧を出さない）。
buildContext( input ) {
    return {
        kind: 'input',
        question: this.getMessageText( input ),
        labels: [],
        // 回答の吹き出しに出す項目の一覧（項目名・種類・候補）
        fields: this.extractFields( input ).map(( field ) => ({
            name: field.name,
            label: field.label,
            type: field.type,
            options: field.options
        }))
    };
}
/*
##################################################
   回答の吹き出し（提示した項目の一覧）
##################################################
*/
// 回答の吹き出しに付ける内容を作る（AiAssistantChat.createUserMessageElement の choice に渡す）。
// context  … buildContext の戻り値
// values   … 送信した各項目の値（{ name: { value, source } }）。フォームを使わなかった場合は null
// selected … フォームから送信したか
buildAnswerSummary( context, values, selected ) {
    if ( context?.kind !== 'input' || !Array.isArray( context.fields ) || !context.fields.length ) return null;
    return {
        kind: 'input',
        selected: ( selected === true && values !== null && typeof values === 'object'),
        fields: context.fields,
        values: ( values !== null && typeof values === 'object') ? values : {}
    };
}
// 履歴の tool_result（FTE14456 で作った本文）から、各項目の値（JSON）を取り出す。
// 本文の最終行が JSON になっている。取り出せなければ null。
parseToolResultValues( text ) {
    if ( typeof text !== 'string') return null;
    const lines = text.trim().split('\n');
    const last = lines[ lines.length - 1 ] ?? '';
    if ( !last.startsWith('{') ) return null;
    try {
        const parsed = JSON.parse( last );
        return ( parsed !== null && typeof parsed === 'object') ? parsed : null;
    } catch ( error ) {
        return null;
    }
}
// 回答の吹き出しの下部に出す、提示した項目の一覧（開閉式。初期状態は閉じる）。
// 見た目は ask_user_choice の選択肢一覧（aiAssistantChatUserMessageChoices）と揃える。
// 候補のある項目は候補を並べ、選んだ候補（または「その他」で入力した値）に印を付ける。
createAnswerSummaryElement( summary ) {
    const fields = summary.fields;
    const selected = summary.selected === true;
    const details = document.createElement('details');
    details.classList.add('aiAssistantChatUserMessageChoices', 'aiAssistantChatUserMessageInputs');

    const head = document.createElement('summary');
    head.classList.add('aiAssistantChatUserMessageChoicesSummary');
    head.innerText = selected
        ? getMessage.FTE14461( fields.length )
        : getMessage.FTE14462( fields.length );
    details.appendChild( head );

    const item = ( iconName, text, isAnswer ) => {
        const li = document.createElement('li');
        li.classList.add('aiAssistantChatUserMessageChoiceItem');
        if ( isAnswer ) li.classList.add('aiAssistantChatUserMessageChoiceItemSelected');
        li.innerHTML = `${ fn.html.icon( iconName ) }<span class="aiAssistantChatUserMessageChoiceLabel">${ fn.escape( text ) }</span>`;
        return li;
    };

    for ( const field of fields ) {
        const answer = selected ? ( summary.values[ field.name ] ?? null ) : null;
        const group = document.createElement('div');
        group.classList.add('aiAssistantChatUserMessageInputField');

        const label = document.createElement('div');
        label.classList.add('aiAssistantChatUserMessageInputLabel');
        label.innerText = field.label;
        group.appendChild( label );

        const list = document.createElement('ul');
        list.classList.add('aiAssistantChatUserMessageChoiceList');
        const options = Array.isArray( field.options ) ? field.options : [];
        const source = answer?.source;
        const value = String( answer?.value ?? '');
        if ( options.length ) {
            // 候補から選んだ場合は値が一致する最初の候補だけに印を付ける
            const answerIndex = ( source === 'option')
                ? options.findIndex(( opt ) => String( opt.value ) === value ) : -1;
            options.forEach(( opt, index ) => {
                list.appendChild( item( index === answerIndex ? 'check' : 'minus', opt.label, index === answerIndex ) );
            });
            if ( field.type === 'choice_or_input' && source === 'input') {
                list.appendChild( item('check', `${ getMessage.FTE14454 }: ${ value }`, true ) );
            }
        } else if ( selected ) {
            // 候補の無い項目は入力した値を出す
            list.appendChild( source === 'input'
                ? item('check', value, true )
                : item('minus', getMessage.FTE14455, false ) );
        }
        if ( selected && options.length && source === 'empty') {
            list.appendChild( item('minus', getMessage.FTE14455, false ) );
        }
        if ( list.childElementCount ) group.appendChild( list );
        details.appendChild( group );
    }
    return details;
}
/*
##################################################
   フォームの描画
##################################################
*/
showForm( input ) {
    const fields = this.extractFields( input );
    if ( !fields.length ) return;
    this.chat.updateChat({ role: 'userInput', element: this.createFormElement( fields ) }, false );
}
createFormElement( fields ) {
    const formId = `aiAssistantUserInput${ ++this.formCounter }`;
    const el = document.createElement('li');
    // aiAssistantChatUserChoice … 選択肢と同じく末尾に保持し、次の発言で取り除く対象にする
    el.classList.add('aiAssistantChatItem', 'aiAssistantChatUserChoice', 'aiAssistantChatUserInput');
    el.innerHTML = `<div class="aiAssistantChatItemInner aiAssistantChatUserChoiceInner aiAssistantChatUserInputInner"></div>`;
    const inner = el.querySelector('.aiAssistantChatUserInputInner');

    const form = document.createElement('div');
    form.classList.add('aiAssistantChatUserInputForm');
    // 送信時に項目の定義を参照できるよう、要素に持たせておく
    form._fields = fields;

    fields.forEach(( field, index ) => {
        form.appendChild( this.createFieldElement( field, `${ formId }_${ index }` ) );
    });

    const error = document.createElement('p');
    error.classList.add('aiAssistantChatUserInputError');

    const footer = document.createElement('div');
    footer.classList.add('aiAssistantChatUserInputFooter');
    footer.innerHTML = fn.html.iconButton('check', fn.escape( getMessage.FTE14451 ),
        'itaButton aiAssistantChatUserInputSubmit', { action: 'positive', type: 'userInputSubmit'});

    const note = document.createElement('p');
    note.classList.add('aiAssistantChatUserChoiceNote');
    note.innerText = getMessage.FTE14452;

    inner.append( form, error, footer, note );
    return el;
}
createFieldElement( field, id ) {
    const row = document.createElement('div');
    row.classList.add('aiAssistantChatUserInputField');
    row.dataset.name = field.name;
    row.dataset.fieldType = field.type;

    const label = document.createElement('div');
    label.classList.add('aiAssistantChatUserInputLabel');
    label.innerHTML = `<label for="${ fn.escape( id ) }">${ fn.escape( field.label ) }</label>`
        + ( field.required ? `<span class="aiAssistantChatUserInputRequired">${ fn.escape( getMessage.FTE14453 ) }</span>` : '');
    row.appendChild( label );

    if ( field.description ) {
        const desc = document.createElement('p');
        desc.classList.add('aiAssistantChatUserInputDescription');
        desc.innerText = field.description;
        row.appendChild( desc );
    }

    const body = document.createElement('div');
    body.classList.add('aiAssistantChatUserInputBody');

    switch ( field.type ) {
        case 'select':
        case 'choice_or_input': {
            const list = document.createElement('ul');
            list.classList.add('aiAssistantChatUserInputRadioList');
            const groupName = `${ id }_radio`;
            const hasCustom = ( field.type === 'choice_or_input' && field.allowCustom );
            field.options.forEach(( opt, optIndex ) => {
                const checked = ( field.default !== '' && ( field.default === opt.value || field.default === opt.label ) );
                list.appendChild( this.createRadioItem( groupName, `${ id }_${ optIndex }`, String( optIndex ), opt.label, checked ) );
            });
            if ( hasCustom ) {
                // 「その他（入力）」… 選んだときだけ入力欄を有効にする
                const item = this.createRadioItem( groupName, `${ id }_custom`, '__custom__', getMessage.FTE14454, false );
                item.classList.add('aiAssistantChatUserInputRadioCustom');
                const customEl = this.createTextInput( field.inputType, `${ id }_customInput`, '', field.placeholder,
                    'aiAssistantChatUserInputCustomInput');
                item.appendChild( customEl );
                this.setInputDisabled( item.querySelector('.aiAssistantChatUserInputCustomInput'), true );
                list.appendChild( item );
            }
            body.appendChild( list );
            // ラベルの for は最初のラジオに向ける
            label.querySelector('label').htmlFor = `${ id }_0`;
            break;
        }
        case 'datetime':
        case 'text':
        default: {
            const inputType = ( field.type === 'datetime') ? 'datetime' : 'text';
            body.appendChild( this.createTextInput( inputType, id, field.default, field.placeholder ) );
            break;
        }
    }
    row.appendChild( body );
    return row;
}
createRadioItem( name, id, value, labelText, checked ) {
    const item = document.createElement('li');
    item.classList.add('aiAssistantChatUserInputRadioItem');
    const radio = document.createElement('input');
    radio.type = 'radio';
    radio.name = name;
    radio.id = id;
    radio.value = value;
    radio.checked = checked;
    radio.classList.add('aiAssistantChatUserInputRadio');
    radio.dataset.type = 'userInputRadio';
    const label = document.createElement('label');
    label.htmlFor = id;
    label.classList.add('aiAssistantChatUserInputRadioLabel');
    label.innerText = labelText;
    item.append( radio, label );
    return item;
}
// 入力欄を作る。戻り値は DOM に追加する要素
// （datetime は common.js の fn.html.dateInput による入力欄＋カレンダーボタンのコンテナ）。
// extraClass … 入力欄（input）自体に付けるクラス
createTextInput( inputType, id, value, placeholder, extraClass = '') {
    if ( inputType === 'datetime') {
        // 日時は common.js の日時入力（fn.html.dateInput）とカレンダーダイアログ（fn.setDatePickerEvent）を使う
        const classNames = [ 'aiAssistantChatUserInputText', 'aiAssistantChatUserInputDatetime'];
        if ( extraClass ) classNames.push( extraClass );
        const wrap = document.createElement('div');
        wrap.innerHTML = fn.html.dateInput('hm', classNames, fn.escape( this.normalizeDatetime( value ) ), id );
        const container = wrap.firstElementChild;
        fn.setDatePickerEvent( $( container.querySelector('input') ), getMessage.FTE01134 );
        return container;
    }
    const input = document.createElement('input');
    input.id = id;
    input.classList.add('input', 'aiAssistantChatUserInputText');
    if ( extraClass ) input.classList.add( extraClass );
    input.autocomplete = 'off';
    input.type = 'text';
    if ( value ) input.value = value;
    if ( placeholder ) input.placeholder = placeholder;
    return input;
}
// 入力欄の有効／無効を切り替える（日時入力はカレンダーボタンも合わせる）
setInputDisabled( input, disabled ) {
    input.disabled = disabled;
    const button = input.closest('.inputDateContainer')?.querySelector('.inputDateCalendarButton');
    if ( button ) button.disabled = disabled;
}
/*
##################################################
   フォームの操作
##################################################
*/
// ラジオの切り替え：「その他」を選んだときだけ入力欄を有効にする
radioChange( radio ) {
    const list = radio.closest('.aiAssistantChatUserInputRadioList');
    const customInput = list?.querySelector('.aiAssistantChatUserInputCustomInput');
    if ( !customInput ) return;
    const isCustom = ( radio.value === '__custom__' && radio.checked );
    this.setInputDisabled( customInput, !isCustom );
    if ( isCustom ) customInput.focus();
}
// 送信ボタン：入力内容を検証し、回答として送信する
async submit( button ) {
    const el = button.closest('.aiAssistantChatUserInput');
    const form = el?.querySelector('.aiAssistantChatUserInputForm');
    const errorEl = el?.querySelector('.aiAssistantChatUserInputError');
    if ( !form || !Array.isArray( form._fields ) ) return;

    const answers = [];
    const errors = [];
    form.querySelectorAll('.aiAssistantChatUserInputInvalid')
        .forEach(( item ) => item.classList.remove('aiAssistantChatUserInputInvalid'));

    form._fields.forEach(( field, index ) => {
        const row = form.querySelectorAll('.aiAssistantChatUserInputField')[ index ];
        if ( !row ) return;
        const answer = this.readField( field, row );
        if ( answer.error ) {
            errors.push( answer.error );
            row.classList.add('aiAssistantChatUserInputInvalid');
        } else {
            answers.push( answer );
        }
    });

    if ( errors.length ) {
        if ( errorEl ) errorEl.innerText = errors.join('\n');
        return;
    }
    if ( errorEl ) errorEl.innerText = '';

    // 画面（吹き出し・履歴）に出す回答と、LLM へ tool_result として返す内容を作る
    const displayText = answers.map(( a ) => `${ a.label }: ${ a.display === '' ? getMessage.FTE14455 : a.display }`).join('\n');
    const values = {};
    for ( const a of answers ) {
        values[ a.name ] = { label: a.label, value: a.value, source: a.source };
    }
    const toolResultText = getMessage.FTE14456( displayText, JSON.stringify( values ) );
    // inputValues … 回答の吹き出しに提示した項目の一覧を出すために使う
    await this.chat.sendMessage( displayText, { choiceSelected: true, toolResultText, inputValues: values });
}
// 項目1件の値を読み取る。{ name, label, value, display, source } か { error } を返す。
// source … option（候補から選択）／ input（入力）／ empty（未入力）
readField( field, row ) {
    const base = { name: field.name, label: field.label };
    if ( field.type === 'select' || field.type === 'choice_or_input') {
        const checked = row.querySelector('.aiAssistantChatUserInputRadio:checked');
        if ( !checked ) {
            return field.required ? { error: getMessage.FTE14457( field.label ) } : { ...base, value: '', display: '', source: 'empty' };
        }
        if ( checked.value === '__custom__') {
            const input = row.querySelector('.aiAssistantChatUserInputCustomInput');
            const value = this.readInputValue( input, field.inputType );
            if ( value === '') return { error: getMessage.FTE14457( field.label ) };
            return { ...base, value, display: value, source: 'input' };
        }
        const opt = field.options[ Number( checked.value ) ];
        if ( !opt ) return { error: getMessage.FTE14457( field.label ) };
        return { ...base, value: opt.value, display: `${ opt.label }${ getMessage.FTE14458 }`, source: 'option' };
    }
    const input = row.querySelector('.aiAssistantChatUserInputText');
    const value = this.readInputValue( input, field.type === 'datetime' ? 'datetime' : 'text');
    if ( value === '') {
        return field.required ? { error: getMessage.FTE14457( field.label ) } : { ...base, value: '', display: '', source: 'empty' };
    }
    return { ...base, value, display: value, source: 'input' };
}
readInputValue( input, inputType ) {
    const raw = String( input?.value ?? '').trim();
    if ( raw === '') return '';
    return ( inputType === 'datetime') ? this.normalizeDatetime( raw ) : raw;
}
/*
##################################################
   日時の変換
##################################################
*/
// 日時（YYYY/MM/DD HH:mm[:ss] や YYYY-MM-DDTHH:mm 等）→ ITA の表示形式（YYYY/MM/DD HH:mm）。
// 入力欄の値はカレンダーダイアログ（fn.datePickerDialog）がこの形式で返すため、
// 初期値や手入力の値もこの形式に揃える。解釈できない値はそのまま返す（初期値の場合は呼び出し側で扱う）。
normalizeDatetime( value ) {
    const text = String( value ?? '').trim();
    const m = text.match(/^(\d{4})[\/-](\d{1,2})[\/-](\d{1,2})[ T](\d{1,2}):(\d{2})/);
    if ( !m ) return text;
    const pad = ( n ) => String( n ).padStart( 2, '0');
    return `${ m[1] }/${ pad( m[2] ) }/${ pad( m[3] ) } ${ pad( m[4] ) }:${ m[5] }`;
}

}

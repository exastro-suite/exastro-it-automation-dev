-- WorkspaceDB管理
CREATE TABLE IF NOT EXISTS T_COMN_WORKSPACE_DB_INFO
(
    PRIMARY_KEY                     VARCHAR(40),                                -- 主キー
    WORKSPACE_ID                    VARCHAR(255),                               -- workspaceのID
    DB_HOST                         VARCHAR(255),                               -- ホスト
    DB_PORT                         INT,                                        -- ポート
    DB_DATABASE                     VARCHAR(255),                               -- DB名
    DB_USER                         VARCHAR(255),                               -- ユーザ
    DB_PASSWORD                     VARCHAR(255),                               -- パスワード
    MONGO_CONNECTION_STRING         VARCHAR(512),                               -- MONGOの接続用URL
    MONGO_DATABASE                  VARCHAR(255),                               -- MONGODB名
    MONGO_USER                      VARCHAR(255),                               -- MONGOユーザ
    MONGO_PASSWORD                  VARCHAR(255),                               -- MONGOパスワード
    NO_INSTALL_DRIVER               LONGTEXT,                                   -- インストールしていないドライバ名
    NOTE                            TEXT,                                       -- 備考
    DISUSE_FLAG                     VARCHAR(1)  ,                               -- 廃止フラグ
    LAST_UPDATE_TIMESTAMP           DATETIME(6),                                -- 最終更新日時
    LAST_UPDATE_USER                VARCHAR(40),                                -- 最終更新者
    PRIMARY KEY(PRIMARY_KEY)
)ENGINE = InnoDB, CHARSET = utf8mb4, COLLATE = utf8mb4_bin, ROW_FORMAT=COMPRESSED ,KEY_BLOCK_SIZE=8;




-- ワークスペース同期履歴
CREATE TABLE IF NOT EXISTS T_WORKSPACE_SYNC_LOG
(
    SYNC_ID                         VARCHAR(40),                                -- 主キー
    STATUS                          VARCHAR(40),                                -- ステータス
    FROM_WORKSPACE_ID               VARCHAR(255),                               -- 同期元のワークスペースID
    TO_WORKSPACE_ID                 VARCHAR(255),                               -- 同期先のワークスペースID
    EXPORT_EXECUTION_NO             VARCHAR(40),                                -- エクスポートの作業実行No
    IMPORT_EXECUTION_NO             VARCHAR(40),                                -- インポート用の作業実行No
    MODE                            VARCHAR(40),                                -- モード
    ABOLISHED_TYPE                  VARCHAR(40),                                -- 廃止情報
    JOURNAL_TYPE                    VARCHAR(40),                                -- 履歴情報
    SPECIFIED_TIME                  DATETIME(6)  ,                              -- 指定時刻
    FILE_NAME                       VARCHAR(255),                               -- ファイル名
    EXECUTION_USER                  VARCHAR(255),                               -- 実行ユーザ
    LANGUAGE                        VARCHAR(40),                                -- 言語
    JSON_STORAGE_ITEM               LONGTEXT,                                   -- 対象メニューの一覧
    REGISTER_TIMESTAMP              DATETIME(6)  ,                              -- 登録日時
    NOTE                            TEXT,                                       -- 備考
    DISUSE_FLAG                     VARCHAR(1)  ,                               -- 廃止フラグ
    LAST_UPDATE_TIMESTAMP           DATETIME(6),                                -- 最終更新日時
    LAST_UPDATE_USER                VARCHAR(40),                                -- 最終更新者
    PRIMARY KEY(SYNC_ID)
)ENGINE = InnoDB, CHARSET = utf8mb4, COLLATE = utf8mb4_bin, ROW_FORMAT=COMPRESSED ,KEY_BLOCK_SIZE=8;

CREATE TABLE IF NOT EXISTS T_WORKSPACE_SYNC_LOG_JNL
(
    JOURNAL_SEQ_NO                  VARCHAR(40),                                -- 履歴用シーケンス
    JOURNAL_REG_DATETIME            DATETIME(6),                                -- 履歴用変更日時
    JOURNAL_ACTION_CLASS            VARCHAR (8),                                -- 履歴用変更種別
    SYNC_ID                         VARCHAR(40),                                -- 主キー
    STATUS                          VARCHAR(40),                                -- ステータス
    FROM_WORKSPACE_ID               VARCHAR(255),                               -- 同期元のワークスペースID
    TO_WORKSPACE_ID                 VARCHAR(255),                               -- 同期先のワークスペースID
    EXPORT_EXECUTION_NO             VARCHAR(40),                                -- エクスポートの作業実行No
    IMPORT_EXECUTION_NO             VARCHAR(40),                                -- インポート用の作業実行No
    MODE                            VARCHAR(40),                                -- モード
    ABOLISHED_TYPE                  VARCHAR(40),                                -- 廃止情報
    JOURNAL_TYPE                    VARCHAR(40),                                -- 履歴情報
    SPECIFIED_TIME                  DATETIME(6)  ,                              -- 指定時刻
    FILE_NAME                       VARCHAR(255),                               -- ファイル名
    EXECUTION_USER                  VARCHAR(255),                               -- 実行ユーザ
    LANGUAGE                        VARCHAR(40),                                -- 言語
    JSON_STORAGE_ITEM               LONGTEXT,                                   -- 対象メニューの一覧
    REGISTER_TIMESTAMP              DATETIME(6)  ,                              -- 登録日時
    NOTE                            TEXT,                                       -- 備考
    DISUSE_FLAG                     VARCHAR(1)  ,                               -- 廃止フラグ
    LAST_UPDATE_TIMESTAMP           DATETIME(6),                                -- 最終更新日時
    LAST_UPDATE_USER                VARCHAR(40),                                -- 最終更新者
    PRIMARY KEY(JOURNAL_SEQ_NO)
)ENGINE = InnoDB, CHARSET = utf8mb4, COLLATE = utf8mb4_bin, ROW_FORMAT=COMPRESSED ,KEY_BLOCK_SIZE=8;



-- インデックス
--  CREATE INDEX IND_T_COMN_WORKSPACE_DB_INFO_01 ON T_COMN_WORKSPACE_DB_INFO (DISUSE_FLAG);
SET @exist := (
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.STATISTICS
    WHERE table_schema = DATABASE()
        AND table_name   = 'T_COMN_WORKSPACE_DB_INFO'
        AND index_name   = 'IND_T_COMN_WORKSPACE_DB_INFO_01'
);
SET @sql := IF(@exist = 0,
    'CREATE INDEX IND_T_COMN_WORKSPACE_DB_INFO_01 ON T_COMN_WORKSPACE_DB_INFO (DISUSE_FLAG)',
    'SELECT 1'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

--  CREATE INDEX IND_T_WORKSPACE_SYNC_LOG_01 ON T_WORKSPACE_SYNC_LOG (STATUS, REGISTER_TIMESTAMP);
SET @exist := (
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.STATISTICS
    WHERE table_schema = DATABASE()
        AND table_name   = 'T_WORKSPACE_SYNC_LOG'
        AND index_name   = 'IND_T_WORKSPACE_SYNC_LOG_01'
);
SET @sql := IF(@exist = 0,
    'CREATE INDEX IND_T_WORKSPACE_SYNC_LOG_01 ON T_WORKSPACE_SYNC_LOG (STATUS, REGISTER_TIMESTAMP)',
    'SELECT 1'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

--  CREATE INDEX IND_T_WORKSPACE_SYNC_LOG_02 ON T_WORKSPACE_SYNC_LOG (REGISTER_TIMESTAMP);
SET @exist := (
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.STATISTICS
    WHERE table_schema = DATABASE()
        AND table_name   = 'T_WORKSPACE_SYNC_LOG'
        AND index_name   = 'IND_T_WORKSPACE_SYNC_LOG_02'
);
SET @sql := IF(@exist = 0,
    'CREATE INDEX IND_T_WORKSPACE_SYNC_LOG_02 ON T_WORKSPACE_SYNC_LOG (REGISTER_TIMESTAMP)',
    'SELECT 1'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

--  CREATE INDEX IND_T_WORKSPACE_SYNC_LOG_JNL_01 ON T_WORKSPACE_SYNC_LOG_JNL (SYNC_ID);
SET @exist := (
    SELECT COUNT(*)
    FROM INFORMATION_SCHEMA.STATISTICS
    WHERE table_schema = DATABASE()
        AND table_name   = 'T_WORKSPACE_SYNC_LOG_JNL'
        AND index_name   = 'IND_T_WORKSPACE_SYNC_LOG_JNL_01'
);
SET @sql := IF(@exist = 0,
    'CREATE INDEX IND_T_WORKSPACE_SYNC_LOG_JNL_01 ON T_WORKSPACE_SYNC_LOG_JNL (SYNC_ID)',
    'SELECT 1'
);
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;





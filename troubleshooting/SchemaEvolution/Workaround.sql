-- Ideally formats like parquet should be used to avoid challenges with schema evolution leading to errors as below:
--HIVE_PARTITION_SCHEMA_MISMATCH: There is a mismatch between the table and partition schemas. 
--The types are incompatible and cannot be coerced. The column 'promptokens' in table 'genai-gateway_dev_db.genai_gateway_all_data_confidential_dev_firehose' is declared as type 'int', but partition 'trn_dt=20240812/app_id=admin' declared column 'streaming' as type 'boolean'.

CREATE EXTERNAL TABLE genai_gateway_all_data_confidential_dev_firehose_new (
    `transactionid` string COMMENT 'from deserializer', 
  `dt` string COMMENT 'from deserializer', 
  `transactionstartdate` string COMMENT 'from deserializer', 
  `requestid` string COMMENT 'from deserializer', 
  `requestdatetime` string COMMENT 'from deserializer', 
  `appid` string COMMENT 'from deserializer', 
  `provider` string COMMENT 'from deserializer', 
  `costcenter` string COMMENT 'from deserializer', 
  `userid` string COMMENT 'from deserializer', 
  `prompttokens` string COMMENT 'from deserializer', 
  `completiontokens` string COMMENT 'from deserializer', 
  `processingtime` double COMMENT 'from deserializer', 
  `transactionendtime` string COMMENT 'from deserializer', 
  `requestbody` string COMMENT 'from deserializer', 
  `responsebody` string COMMENT 'from deserializer', 
  `promptokens` int COMMENT 'from deserializer', 
  `streaming` boolean COMMENT 'from deserializer'
)
PARTITIONED BY (trn_dt STRING, app_id STRING)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES (
  'ignore.malformed.json' = 'true',
  'case.insensitive' = 'true'
)
STORED AS INPUTFORMAT 'org.apache.hadoop.mapred.TextInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION 's3://XXXXXXXXXXXX-genai-gateway-dev/genai-gateway_all_data_confidential_dev_firehose/'
TBLPROPERTIES ('has_encrypted_data'='false');



CREATE EXTERNAL TABLE genai_gateway_metrics_dev_firehose_new (
  `transactionid` string COMMENT 'from deserializer', 
  `dt` string COMMENT 'from deserializer', 
  `transactionstartdate` string COMMENT 'from deserializer', 
  `requestid` string COMMENT 'from deserializer', 
  `requestdatetime` string COMMENT 'from deserializer', 
  `appid` string COMMENT 'from deserializer', 
  `provider` string COMMENT 'from deserializer', 
  `costcenter` string COMMENT 'from deserializer', 
  `userid` string COMMENT 'from deserializer', 
  `prompttokens` string COMMENT 'from deserializer', 
  `completiontokens` string COMMENT 'from deserializer', 
  `processingtime` double COMMENT 'from deserializer', 
  `transactionendtime` string COMMENT 'from deserializer', 
  `promptokens` int COMMENT 'from deserializer', 
  `streaming` boolean COMMENT 'from deserializer'
)
PARTITIONED BY (trn_dt STRING, app_id STRING)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES (
  'ignore.malformed.json' = 'true',
  'case.insensitive' = 'true'
)
STORED AS INPUTFORMAT 'org.apache.hadoop.mapred.TextInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION 's3://XXXXXXXXXXXX-genai-gateway-dev/genai-gateway_metrics_dev_firehose/'
TBLPROPERTIES ('has_encrypted_data'='false');


msck repair table genai_gateway_all_data_confidential_dev_firehose_new;
msck repair table genai_gateway_metrics_dev_firehose_new;
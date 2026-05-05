**-> Missing observation units**



SELECT COUNT(\*) AS missing\_units\_count

FROM OPENROWSET(

&#x20;   BULK 'https://bigdatagovernance.blob.core.windows.net/synthea-data/raw/observations.csv',

&#x20;   FORMAT = 'CSV',

&#x20;   PARSER\_VERSION = '2.0',

&#x20;   FIRSTROW = 2,

&#x20;   FIELDTERMINATOR = ',',

&#x20;   ROWTERMINATOR = '\\n'

) WITH (

&#x20;   \[date] VARCHAR(50) 1,

&#x20;   patient VARCHAR(50) 2,

&#x20;   encounter VARCHAR(50) 3,

&#x20;   code VARCHAR(20) 4,

&#x20;   description VARCHAR(200) 5,

&#x20;   value VARCHAR(20) 6,

&#x20;   units VARCHAR(20) 7,

&#x20;   type VARCHAR(50) 8

) AS obs

WHERE units IS NULL;



**-> Out-of-range temperature (code '8310-5') – with TOP 5000**



SELECT COUNT(\*) AS out\_of\_range\_temp 

FROM (

&#x20;   SELECT TOP 5000 

&#x20;       code COLLATE Latin1\_General\_100\_BIN2\_UTF8 AS code, 

&#x20;       value COLLATE Latin1\_General\_100\_BIN2\_UTF8 AS value

&#x20;   FROM OPENROWSET(

&#x20;       BULK 'https://bigdatagovernance.blob.core.windows.net/synthea-data/raw/observations.csv',

&#x20;       FORMAT = 'CSV',

&#x20;       PARSER\_VERSION = '2.0',

&#x20;       FIRSTROW = 2,

&#x20;       FIELDTERMINATOR = ','

&#x20;   ) WITH (

&#x20;       code VARCHAR(20) 4,

&#x20;       value VARCHAR(20) 6

&#x20;   ) AS obs

) AS sub

WHERE code = '8310-5' 

&#x20; AND (TRY\_CAST(value AS FLOAT) < 35 OR TRY\_CAST(value AS FLOAT) > 42);



**-> Inner join (displays all columns)**



SELECT c.\*

FROM

&#x20;   OPENROWSET(

&#x20;       BULK 'https://bigdatagovernance.blob.core.windows.net/synthea-data/raw/conditions.csv',

&#x20;       FORMAT = 'CSV',

&#x20;       PARSER\_VERSION = '2.0',

&#x20;       FIRSTROW = 2,

&#x20;       FIELDTERMINATOR = ',',

&#x20;       ROWTERMINATOR = '\\n'

&#x20;   ) 

&#x20;   WITH (

&#x20;       \[START] VARCHAR(50) 1,

&#x20;       \[STOP] VARCHAR(50) 2,

&#x20;       PATIENT VARCHAR(50) 3,

&#x20;       ENCOUNTER VARCHAR(50) 4,

&#x20;       \[CODE] VARCHAR(20) 5,

&#x20;       DESCRIPTION VARCHAR(200) 6

&#x20;   ) AS c

INNER JOIN

&#x20;   OPENROWSET(

&#x20;       BULK 'https://bigdatagovernance.blob.core.windows.net/synthea-data/raw/encounters.csv',

&#x20;       FORMAT = 'CSV',

&#x20;       PARSER\_VERSION = '2.0',

&#x20;       FIRSTROW = 2,

&#x20;       FIELDTERMINATOR = ',',

&#x20;       ROWTERMINATOR = '\\n'

&#x20;   ) 

&#x20;   WITH (

&#x20;       Id VARCHAR(50) 1

&#x20;   ) AS e

ON c.ENCOUNTER = e.Id;



**-> Simple file existence test (patients.csv)**



SELECT TOP 10 \*

FROM OPENROWSET(

&#x20;   BULK 'https://bigdatagovernance.blob.core.windows.net/synthea-data/raw/patients.csv',

&#x20;   FORMAT = 'CSV',

&#x20;   PARSER\_VERSION = '2.0',

&#x20;   FIRSTROW = 2,

&#x20;   FIELDTERMINATOR = ','

) 

WITH (

&#x20;   Id VARCHAR(50) 1,

&#x20;   FIRST VARCHAR(50) 8

) AS pat;








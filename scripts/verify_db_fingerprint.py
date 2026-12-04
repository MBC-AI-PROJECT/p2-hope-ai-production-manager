"""P2 TEST/DEV public-schema fingerprint. PostgreSQL, read-only, no raw rows exported."""
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
from typing import LiteralString

import psycopg
from psycopg import sql

QUERIES: dict[str, LiteralString] = {
    'relations': """SELECT c.relname, c.relkind, c.relpersistence, c.relrowsecurity,
        c.relforcerowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f','S') ORDER BY c.relname COLLATE "C" """,
    'columns': """SELECT c.relname,a.attnum,a.attname,format_type(a.atttypid,a.atttypmod),
        a.attnotnull,pg_get_expr(d.adbin,d.adrelid),a.attidentity,a.attgenerated,
        CASE WHEN a.attcollation=0 THEN NULL ELSE a.attcollation::regcollation::text END
        FROM pg_attribute a JOIN pg_class c ON c.oid=a.attrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace LEFT JOIN pg_attrdef d
        ON d.adrelid=a.attrelid AND d.adnum=a.attnum
        WHERE n.nspname='public' AND c.relkind IN ('r','p','v','m','f') AND a.attnum>0 AND NOT a.attisdropped
        ORDER BY c.relname COLLATE "C",a.attnum""",
    'constraints': """SELECT c.relname,k.conname,k.contype,pg_get_constraintdef(k.oid,false),k.convalidated,
        k.condeferrable,k.condeferred FROM pg_constraint k JOIN pg_class c ON c.oid=k.conrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public'
        ORDER BY c.relname COLLATE "C",k.conname COLLATE "C" """,
    'indexes': """SELECT c.relname,i.relname,pg_get_indexdef(x.indexrelid,0,false),x.indisvalid,x.indisready
        FROM pg_index x JOIN pg_class c ON c.oid=x.indrelid JOIN pg_class i ON i.oid=x.indexrelid
        JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public'
        ORDER BY c.relname COLLATE "C",i.relname COLLATE "C" """,
    'triggers': """SELECT c.relname,t.tgname,t.tgenabled,pg_get_triggerdef(t.oid,false)
        FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND NOT t.tgisinternal ORDER BY c.relname COLLATE "C",t.tgname COLLATE "C" """,
    'functions': """SELECT p.proname,pg_get_function_identity_arguments(p.oid),pg_get_functiondef(p.oid)
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
        WHERE n.nspname='public' AND p.prokind IN ('f','p','w') ORDER BY 1,2""",
    'views': """SELECT c.relname,pg_get_viewdef(c.oid,false) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind IN ('v','m') ORDER BY c.relname COLLATE "C" """,
    'enums': """SELECT t.typname,e.enumsortorder,e.enumlabel FROM pg_enum e JOIN pg_type t ON t.oid=e.enumtypid
        JOIN pg_namespace n ON n.oid=t.typnamespace WHERE n.nspname='public' ORDER BY t.typname COLLATE "C",e.enumsortorder""",
    'sequences': """SELECT c.relname,format_type(s.seqtypid,NULL),s.seqstart,s.seqincrement,s.seqmax,s.seqmin,s.seqcache,s.seqcycle
        FROM pg_sequence s JOIN pg_class c ON c.oid=s.seqrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' ORDER BY c.relname COLLATE "C" """,
    'policies': """SELECT tablename,policyname,permissive,roles,cmd,qual,with_check FROM pg_policies
        WHERE schemaname='public' ORDER BY tablename COLLATE "C",policyname COLLATE "C" """,
}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':'), default=str).encode('utf-8')).hexdigest()


def fingerprint(database, password):
    with psycopg.connect(host='localhost', port=5432, dbname=database, user='p2_backend',
                         password=password, connect_timeout=5) as conn:
        with conn.cursor() as cur:
            cur.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            cur.execute("SET LOCAL TIME ZONE 'UTC'")
            cur.execute('SET LOCAL search_path TO public, pg_catalog')
            cur.execute("SET LOCAL DateStyle TO 'ISO, YMD'")
            cur.execute("SET LOCAL IntervalStyle TO 'iso_8601'")
            cur.execute('SET LOCAL extra_float_digits TO 3')
            cur.execute("SET LOCAL bytea_output TO 'hex'")
            cur.execute("SET LOCAL statement_timeout TO '60s'")
            cur.execute("SET LOCAL row_security TO off")
            cur.execute("SELECT current_database(),current_user,current_setting('transaction_read_only'),current_setting('server_encoding'),current_setting('server_version')")
            identity = cur.fetchone()
            if identity is None:
                raise RuntimeError('Missing DB identity or transaction settings')
            db, user, ro, encoding, version = identity
            if (db,user,ro,encoding)!=(database,'p2_backend','on','UTF8'):
                raise RuntimeError('Unexpected DB identity or transaction settings')
            cur.execute('SELECT version_num FROM public.alembic_version ORDER BY version_num')
            migration=[r[0] for r in cur.fetchall()]
            schema={}
            for key, query in QUERIES.items():
                cur.execute(sql.SQL(query))
                rows=cur.fetchall()
                # Sort canonical records independently of server locale; retain multiplicity.
                schema[key]={'count':len(rows),'sha256':digest(sorted(digest(r) for r in rows))}
            cur.execute("""SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                WHERE n.nspname='public' AND c.relkind IN ('r','p') ORDER BY c.relname COLLATE "C" """)
            tables=[r[0] for r in cur.fetchall()]
            data={}
            for table in tables:
                # ONLY prevents counting inherited/partition rows twice. Hash sorted row text
                # including duplicate rows; JSONB normalizes object keys and represents NULL.
                # ORDER BY alias with COLLATE requires a subquery in PostgreSQL.
                query=sql.SQL('SELECT row_json FROM (SELECT to_jsonb(t)::text AS row_json FROM ONLY {}.{} AS t) AS rows ORDER BY row_json COLLATE "C"').format(sql.Identifier('public'),sql.Identifier(table))
                h=hashlib.sha256(); count=0
                with conn.cursor(name='p2_fingerprint_rows') as stream:
                    stream.execute(query)
                    for (value,) in stream:
                        encoded=value.encode('utf-8')
                        h.update(len(encoded).to_bytes(8,'big')); h.update(encoded); count+=1
                data[table]={'rows':count,'sha256':h.hexdigest()}
            result={'format':'p2-db-fingerprint-v1','database':db,'postgresql':version,'migration':migration,
                    'scope':'public','read_only':True,'table_count':len(tables),'schema':schema,
                    'schema_sha256':digest(schema),'data':data,'data_sha256':digest(data)}
        conn.rollback()
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database',choices=['p2_production_manager_test','p2_production_manager'],default='p2_production_manager_test')
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    if args.output.exists():
        parser.error('Output already exists; choose another filename.')
    password=os.environ.get('P2_DB_PASSWORD') or getpass.getpass('p2_backend DB password: ')
    try:
        result=fingerprint(args.database,password)
        with args.output.open('x',encoding='utf-8') as f:
            json.dump(result,f,ensure_ascii=False,indent=2); f.write('\n')
    except Exception as exc:
        print('ERROR:',type(exc).__name__, '- fingerprint not completed; do not compare a partial result.')
        return 1
    print('PASS:',args.database,'migration=',','.join(result['migration']),'tables=',result['table_count'])
    print('Schema SHA-256:',result['schema_sha256'])
    print('Data SHA-256:',result['data_sha256'])
    print('Output:',args.output.resolve())
    return 0


if __name__=='__main__':
    raise SystemExit(main())

"""Negotiator 독립 Offline CLI. 실제 외부 서비스 연결 기능은 제공하지 않는다."""
import argparse
import json
from pathlib import Path
import sys
import sqlite3
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from negotiator.proposal_journal import ProposalJournal
from negotiator.workflow import Workflow,result_dict
from negotiator.offline_guard import OfflineMeter
from negotiator.canonical_hash import strict_loads,CONTEXT_MAX_BYTES
from negotiator.journal import _Rejected


def read(path): return strict_loads(Path(path).read_bytes(),max_bytes=CONTEXT_MAX_BYTES)


def main(argv=None):
    parser=argparse.ArgumentParser(description='합성 Offline 분석·검토·업무 제안 조회')
    parser.add_argument('--db',type=Path,required=True)
    parser.add_argument('--config',type=Path,default=ROOT/'demo/config.json',help='별도로 고정한 합성 TrustAnchor 및 Review 해시')
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('demo'); p.add_argument('scenario',choices=['all','A','B','C','D1','D2','E','F','G','H'])
    p=sub.add_parser('analyze'); p.add_argument('--input',type=Path,required=True); p.add_argument('--expected-current')
    p=sub.add_parser('review'); p.add_argument('--file',type=Path,required=True); p.add_argument('--key',required=True); p.add_argument('--expected-current',required=True)
    for name in ('analysis','proposal','current','handoff','history','trace'):
        p=sub.add_parser(name); p.add_argument('identifier')
    p=sub.add_parser('finalize'); p.add_argument('identifier'); p.add_argument('--key',required=True); p.add_argument('--subject-hash',required=True)
    p=sub.add_parser('offer'); p.add_argument('identifier'); p.add_argument('--fault',choices=['timeout','error','unknown'])
    args=parser.parse_args(argv)
    with OfflineMeter() as meter:
        try:
            config=read(args.config)
            if config['mode']!='synthetic_demo': raise ValueError('운영 실행 모드는 승인되지 않았습니다.')
            journal=ProposalJournal(args.db,synthetic_review_hashes=frozenset(config['synthetic_review_hashes']))
            workflow=Workflow(journal)
            def analyze(path,expected=None):
                v=read(path)
                return workflow.analyze_case((v['request'],v['context'],v['run_context'],config['manifest'],config['anchor']),expected)
            if args.command=='demo':
                scenarios=[]
                for label in (['A','B','C','D1','D2','E','F','G','H'] if args.scenario=='all' else [args.scenario]):
                    source=ROOT/'demo'/(label+'.input.json'); v=read(source); aid=v['request']['trace']['analysis_id']; project=v['request']['trace']['project_id']
                    item=dict(scenario=label,analysis=analyze(source))
                    if item['analysis']['status'] in ('committed','duplicate'):
                        item['review']=workflow.review(read(ROOT/'demo'/(label+'.review.json')),'RK-'+label,aid)
                        if item['review']['status'] in ('committed','duplicate'):
                            item['finalize']=workflow.finalize(aid,'HK-'+label,journal.get_proposal(aid)['subject_hash'])
                            if item['finalize']['status'] in ('committed','duplicate'): item['mock']=workflow.offer(aid)
                        item['current']=result_dict(journal.workflow_state(project))
                    scenarios.append(item)
                value=dict(scenarios=scenarios,mock=workflow.metrics())
                value['status']='completed' if all(
                    (s['analysis']['status']=='blocked' and 'NEG_STALE_RESPONSE' in (s['analysis'].get('result') or {}).get('validation_codes',[]) if s['scenario']=='H' else
                     s.get('review',{}).get('status') in ('committed','duplicate') and s.get('finalize',{}).get('status') in ('committed','duplicate') and s.get('mock',{}).get('status') in ('received','duplicate') and s.get('current',{}).get('status')=='current')
                    for s in scenarios) and not any(meter.counts.values()) else 'blocked'
            elif args.command=='analyze': value=analyze(args.input,args.expected_current)
            elif args.command=='review': value=workflow.review(read(args.file),args.key,args.expected_current)
            elif args.command=='analysis':
                value=journal.get_analysis(args.identifier)
                if value is None: value=dict(status='blocked',error_code='NEG_ANALYSIS_NOT_FOUND')
            elif args.command=='proposal': value=journal.get_proposal(args.identifier)
            elif args.command=='current': value=result_dict(journal.workflow_state(args.identifier))
            elif args.command=='history': value=journal.handoff_history(args.identifier)
            elif args.command=='handoff':
                original=journal.get_analysis(args.identifier)
                if original is None: value=dict(status='blocked',error_code='NEG_ANALYSIS_NOT_FOUND')
                else:
                    state=journal.workflow_state(original['trace']['project_id'])
                    if state.status!='current': value=result_dict(state)
                    elif state.result['analysis_id']!=args.identifier: value=dict(status='blocked',error_code='NEG_STALE_HANDOFF')
                    else: value=state.result['handoff']
            elif args.command=='trace': value=workflow.traces(args.identifier)
            elif args.command=='finalize': value=workflow.finalize(args.identifier,args.key,args.subject_hash)
            elif args.command=='offer': value=workflow.offer(args.identifier,fault=args.fault)
            payload=value if isinstance(value,dict) else dict(result=value)
            payload=dict(payload,summary='합성 Offline 실행 결과입니다. 고객 승인·계약 승인·실행 권한은 부여하지 않습니다.',external_calls=dict(meter.counts))
            print(json.dumps(payload,ensure_ascii=False,indent=2))
            return 2 if payload.get('status') in ('blocked','unknown','error','timeout','review_required') else 0
        except (_Rejected,ValueError,TypeError,KeyError,OSError,RuntimeError,sqlite3.Error) as error:
            print(json.dumps(dict(status='blocked',summary='입력 또는 저장 상태를 확인할 수 없어 중단했습니다.',error=str(error),external_calls=meter.counts),ensure_ascii=False)); return 2

if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())

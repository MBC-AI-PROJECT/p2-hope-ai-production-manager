"""Read-only review views of all 210 source rows; never approves a label."""
import csv
import html
import json
from collections import Counter,defaultdict
from difflib import SequenceMatcher
from .core import ROOT,DATA,LABELS,read_rows,read_reviews,row_hash,file_hash,normalized,write_json

DEST=ROOT/'docs/bert/review'
BOUNDARY={'conditional_acceptance','explicit_acceptance','revision_requested'}
# AI semantic triage only. These are similarities to inspect, not a finding of leakage.
SEMANTIC_PAIRS=[
 ('BERT-A-09-2','BERT-A-24-2','긍정/수신 확인 뒤 결정을 유보하는 한영 표현. 주제는 다르지만 결정 구조가 유사함.'),
 ('BERT-A-17-2','BERT-A-27-2','자료를 확인했으나 답변을 보류하는 한영 unclear 표현.'),
 ('BERT-A-18-2','BERT-A-34-2','대상을 이해했으나 좋고 나쁨/채택 판단을 못한 한국어 표현.'),
 ('BERT-A-10-3','BERT-A-24-3','변경 요청 후 재검토: 조건부 수락 약속이 있는지 확인.'),
 ('BERT-A-03-4','BERT-A-25-4','사용 권한 확보를 전제로 하는 조건부 승인. 음악/자료화면의 시나리오 차이 검토.'),
 ('BERT-A-04-5','BERT-A-35-5','명시적 수락 뒤 부수적 질문/전달 요청. 영한 의미 구조가 가깝지만 질문 대상은 다름.'),
 ('BERT-A-10-4','BERT-A-21-4','방향에 긍정적이지만 추가 조건 충족 전 최종 승인 아님.'),
 ('BERT-A-13-6','BERT-A-24-6','조건을 수용하지 않고 제안을 종료하는 한영 거절 표현.'),
 ('BERT-A-15-5','BERT-A-29-5','제안된 배치/구성을 그대로 승인하는 한영 표현.'),
 ('BERT-A-17-4','BERT-A-31-4','조건/절차를 요구하면서 승인 의사를 밝히는 영문. 범위와 선행조건 차이 확인.'),
 ('BERT-A-20-4','BERT-A-28-4','별도 버전 제공 시 수락하는 한국어 문형. 해설/수어의 분리가 충분한지 검토.'),
 ('BERT-A-08-2','BERT-A-33-2','대상 자료를 확인했지만 결론이 없는 한영 반응.')]


def build():
    rows=read_rows(); reviews=read_reviews(); by_id={r['sample_id']:r for r in rows}
    review_by={r['sample_id']:r for r in reviews}
    if len(rows)!=210 or len(by_id)!=210 or set(by_id)!=set(review_by):
        raise ValueError('source/review coverage mismatch')
    for r in rows:
        if review_by[r['sample_id']]['source_sha256']!=row_hash(r):
            raise ValueError('stale review source')
    before=file_hash(DATA/'label_review.csv')
    candidates=[]
    for a,b,note in SEMANTIC_PAIRS:
        if by_id[a]['split']==by_id[b]['split']:
            raise ValueError('triage pair must cross splits')
        candidates.append(dict(a=a,b=b,kind='AI_semantic_suspicion',reason=note,confirmed=False))
    # Lower threshold than blocking QA: surface additional lexical candidates for a human.
    for i,a in enumerate(rows):
        for b in rows[i+1:]:
            if a['split']!=b['split'] and a['language']==b['language']:
                score=SequenceMatcher(None,normalized(a['text']),normalized(b['text']),autojunk=False).ratio()
                if score>=.65:
                    candidates.append(dict(a=a['sample_id'],b=b['sample_id'],kind='lexical_triage',score=round(score,4),reason='검사 차단 기준(.88)보다 낮은 검수 후보 기준(.65)',confirmed=False))
    flagged=defaultdict(list)
    for i,pair in enumerate(candidates,1):
        pair['candidate_id']=f'PAIR-{i:03d}'
        for key in ('a','b'):
            flagged[pair[key]].append(pair['candidate_id'])
    def priority(r):
        return 0 if flagged[r['sample_id']] else 1 if r['label'] in BOUNDARY else 2
    ordered=sorted(rows,key=lambda r:(LABELS.index(r['label']),priority(r),r['language'],r['split'],r['sample_id']))
    DEST.mkdir(parents=True,exist_ok=True)
    md=['# 전체 210건 Label Review — 김형석 검수용','',
        '기존 원문과 provisional Label을 그대로 표시합니다. 이 자료는 AI의 사람 검수 완료 선언이 아닙니다.',
        '우선순위: P0 누출 의심 후보 → P1 승인/수정 경계 → P2 나머지. 모든 210건을 확인해야 합니다.',
        '의심 후보는 실제 중복 확정이 아닙니다. 동일한 의도 구조가 같은 시나리오/번역 재사용인지 구별해 주세요.',
        '원본 label_review.csv의 review_status/approved_label/reviewer/reviewed_at/review_notes만 실제 검수 후 작성합니다.','',
        '## 우선 검토 후보','']
    pair_html=[]
    for p in candidates:
        a,b=by_id[p['a']],by_id[p['b']]
        md.extend([f"### {p['candidate_id']} — {p['kind']}",p['reason'],
            f"- {a['sample_id']} | {a['label']} | {a['split']} | {a['language']} | {a['scenario_family_id']}: {a['text']}",
            f"- {b['sample_id']} | {b['label']} | {b['split']} | {b['language']} | {b['scenario_family_id']}: {b['text']}",''])
        pair_html.append('<article><b>'+html.escape(p['candidate_id']+' · '+p['reason'])+'</b>'+''.join(
            '<p><a href="#'+r['sample_id']+'">'+r['sample_id']+'</a> · '+html.escape(r['label']+' / '+r['language']+' / '+r['split']+' / '+r['scenario_family_id'])+'<br>'+html.escape(r['text'])+'</p>' for r in (a,b))+'</article>')
    body=[]
    for label in LABELS:
        group=[r for r in ordered if r['label']==label]
        md.extend([f'## {label} — {len(group)}건','', '| ID | 우선 | 언어 | Split | scenario_family_id | 전체 문장 | 예상 Label | 상태 |','|---|---|---|---|---|---|---|---|'])
        for r in group:
            status=review_by[r['sample_id']]['review_status']
            md.append('| '+' | '.join(str(x).replace('|','\\|').replace('\n',' ') for x in
                [r['sample_id'],'P'+str(priority(r)),r['language'],r['split'],r['scenario_family_id'],r['text'],r['label'],status])+' |')
            body.append('<tr id="'+r['sample_id']+'" data-label="'+label+'" data-lang="'+r['language']+'" data-split="'+r['split']+'" data-priority="'+str(priority(r))+'">'+''.join('<td>'+html.escape(str(x))+'</td>' for x in
                [r['sample_id'],'P'+str(priority(r))+' '+','.join(flagged[r['sample_id']]),r['language'],r['split'],r['scenario_family_id'],r['text'],label,status])+'</tr>')
        md.append('')
    (DEST/'LABEL_REVIEW_ALL_210.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    page='''<!doctype html><html lang="ko"><meta charset="utf-8"><title>210건 전체 라벨 검수 · TEAM HOPE</title>
<style>body{font:16px/1.6 system-ui;margin:24px;color:#182132}h1{font-size:28px}header{background:#edf3fa;padding:18px;border-radius:10px}nav{position:sticky;top:0;background:white;padding:12px 0;z-index:2}select,input{padding:8px;margin:4px}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #d6dde7;padding:10px;vertical-align:top}th{background:#edf3fa}td:nth-child(6){min-width:350px}tr[data-priority="0"]{background:#fff4dd}article{border-left:4px solid #d89921;padding:6px 14px;margin:15px 0}a{color:#1554a0}@media print{nav{display:none}tr{break-inside:avoid}body{margin:0}details{display:block}}</style>
<header><h1>전체 210건 · Label Review</h1><p>TEAM HOPE / 2026-12-08 · 김형석 검수용 · 원본 데이터 수정 없음</p><p><strong>사람 검수 대기.</strong> 예상 Label은 AI provisional 정답입니다. P0 후보 → P1 승인/수정 경계 → P2 순서로 모든 행을 확인하세요. 의심 후보는 중복 확정이 아닙니다.</p><p>검수 결과는 <a href="../../../experiments/communication_bert/data/label_review.csv">원본 Label Review CSV</a>에 작성합니다. <a href="../LABEL_REVIEW_GUIDE.md">검수 안내</a> · 이 페이지는 읽기 전용이며 승인 상태를 자동 변경하지 않습니다.</p></header>
<details><summary>의미·번역·표현 누출 의심 후보 PAIR_COUNT쌍 펼치기</summary>PAIRS</details>
<nav><select id="label"><option value="">전체 클래스</option>LABEL_OPTIONS</select><select id="lang"><option value="">한국어+영어</option><option>ko</option><option>en</option></select><select id="split"><option value="">전체 Split</option><option>train</option><option>validation</option><option>test</option></select><select id="priority"><option value="">전체 우선순위</option><option value="0">P0 누출 의심</option><option value="1">P1 승인·수정 경계</option><option value="2">P2 나머지</option></select><input id="search" placeholder="문장·ID·시나리오 검색"><b id="count">210 / 210건</b></nav>
<table><thead><tr><th>ID</th><th>검토 우선</th><th>언어</th><th>Split</th><th>scenario_family_id</th><th>전체 문장</th><th>예상 Label</th><th>검수 상태</th></tr></thead><tbody>ROWS</tbody></table>
<script>function filter(){let n=0;document.querySelectorAll('tbody tr').forEach(r=>{let ok=['label','lang','split','priority'].every(k=>!document.getElementById(k).value||r.dataset[k]===document.getElementById(k).value);ok=ok&&r.textContent.toLowerCase().includes(document.getElementById('search').value.toLowerCase());r.hidden=!ok;if(ok)n++;});document.getElementById('count').textContent=n+' / 210건';}document.querySelectorAll('select,input').forEach(x=>x.addEventListener('input',filter));</script></html>'''
    page=page.replace('PAIR_COUNT',str(len(candidates))).replace('PAIRS',''.join(pair_html)).replace('LABEL_OPTIONS',''.join('<option>'+x+'</option>' for x in LABELS)).replace('ROWS',''.join(body))
    (DEST/'LABEL_REVIEW_ALL_210.html').write_text(page,encoding='utf-8')
    write_json(DEST/'review-triage.json',dict(candidates=candidates,confirmed_leaks=0,meaning='AI suspicion only; human must adjudicate',rows=210,source_csv_sha256=before,
        counts=dict(Counter(r['label'] for r in rows)),priority_counts=dict(Counter('P'+str(priority(r)) for r in rows)),review_status_counts=dict(Counter(r['review_status'] for r in reviews))))
    if before!=file_hash(DATA/'label_review.csv'):
        raise RuntimeError('Source CSV changed during review preparation')
    return dict(rows=210,candidates=len(candidates),source_csv_unchanged=True,source_csv_sha256=before,
                html_rows=page.count('<tr id='),review_status_counts=dict(Counter(r['review_status'] for r in reviews)))


if __name__=='__main__':
    report=build()
    write_json(ROOT/'docs/bert/evidence/step06-review-pack.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))

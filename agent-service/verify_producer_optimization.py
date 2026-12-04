"""Offline grouped validation. Does not inspect private state or environment keys."""
import io,json,pathlib,sys,time,unittest,subprocess,hashlib,logging
ROOT=pathlib.Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from verify_producer_live_safety import Recorded
dest=ROOT/'evidence/optimization-20261204'
logging.getLogger('asyncio').setLevel(logging.ERROR)
report={'groups':{},'real_model_requests':0,'private_store_access':False,'previous_results_reused':0}
groups=[('new_v04','test_producer_optimization_v04.py'),('regression_preparation','test_producer_live_preparation.py'),('regression_safety','test_producer_live_safety.py'),('regression_runtime','test_producer_runtime.py'),('regression_mapper','test_producer_plan_mapping.py'),('regression_hardening','test_producer_runtime_v02.py')]
for name,pattern in groups:
 stream=io.StringIO();started=time.perf_counter()
 result=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=Recorded).run(unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern))
 (dest/(name+'.txt')).write_text(stream.getvalue(),encoding='utf8')
 report['groups'][name]={'total':result.testsRun,'passed':sum(r['status']=='PASS' for r in result.records),'elapsed_seconds':time.perf_counter()-started,'records':result.records}
 print(name,result.testsRun,'PASS' if result.wasSuccessful() else 'FAIL',flush=True)
 if not result.wasSuccessful():break
report['status']='PASS' if len(report['groups'])==len(groups) and all(g['total']==g['passed'] for g in report['groups'].values()) else 'FAIL'
report['source_hashes']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'producer_runtime.py',ROOT/'producer_live_adapter.py',ROOT/'producer_live_experiment.py',ROOT/'producer_optimization_v04.py',ROOT/'producer_prompt_v04.txt',ROOT/'tests/test_producer_optimization_v04.py']}
(dest/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
sys.exit(0 if report['status']=='PASS' else 1)

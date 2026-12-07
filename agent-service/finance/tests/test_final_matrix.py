"""공식 QA ID별 독립 Method. 관측값 없이 PASS를 등록하지 않는다."""
import unittest
from finance.tests.final_support import Harness
from finance.tests.final_cases import execute

class FinalMatrix(unittest.TestCase):
    pass

def build(case_id):
    def test(self):
        h=Harness(case_id,self)
        try:
            execute(case_id,h)
            self.assertTrue(h.assertions,'검사 없는 시나리오 금지')
        except Exception as exc:
            h.seal('FAIL',type(exc).__name__+': '+str(exc));raise
        else:h.seal()
    test.__doc__='공식 '+case_id+' 개별 입력·결과·호출·Assertion 검증'
    return test

for group,count in (('T',50),('H',15),('ID',8)):
    for number in range(1,count+1):
        case_id=f'FIN-{group}{number:02}'
        setattr(FinalMatrix,'test_'+case_id.replace('-','_'),build(case_id))

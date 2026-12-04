"""Test-only evidence collector. Captures assertions and runtime observations."""
import copy
import unittest
import weakref

class AuditResult(unittest.TextTestResult):
    active=None
    methods={}
    variants=[]
    observations=[]
    previous=weakref.WeakKeyDictionary()
    def startTest(self,test):
        AuditResult.active=test.id()
        self.methods[test.id()]={"status":"RUNNING"}
        super().startTest(test)
    def stopTest(self,test):
        AuditResult.active=None
        super().stopTest(test)
    def addSuccess(self,test):
        self.methods[test.id()]={"status":"PASS"}
        super().addSuccess(test)
    def addFailure(self,test,err):
        self.methods[test.id()]={"status":"FAIL"}
        super().addFailure(test,err)
    def addError(self,test,err):
        self.methods[test.id()]={"status":"ERROR"}
        super().addError(test,err)
    def addSkip(self,test,reason):
        self.methods[test.id()]={"status":"NOT_TESTED","reason":reason}
        super().addSkip(test,reason)
    def addSubTest(self,test,subtest,err):
        self.variants.append({"method":test.id(),"variant":str(subtest),
                              "status":"PASS" if err is None else "FAIL"})
        if err is not None:self.methods[test.id()]={"status":"FAIL"}
        super().addSubTest(test,subtest,err)

def install(Runtime):
    original=Runtime._finish
    def observed(instance,result):
        output=original(instance,result)
        before=AuditResult.previous.get(instance,{})
        ledger=output["call_ledger"]
        delta={key:value-before.get(key,0) for key,value in ledger.items()}
        AuditResult.previous[instance]=dict(ledger)
        AuditResult.observations.append({"method":AuditResult.active or "DEMO_OR_HANDOFF",
            "scenario":output["provenance"].get("fixture_key"),
            "ledger_delta":delta,"result":copy.deepcopy(output)})
        return output
    Runtime._finish=observed
    return original

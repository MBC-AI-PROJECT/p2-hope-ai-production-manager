"""A fixed in-memory B18 response player. No URL, credentials, HTTP or DB."""
from copy import deepcopy
from .contracts import check, ContractError

class MockAdapter:
    def __init__(self,api):
        self._api=deepcopy(api)

    def validate(self,request,case):
        check(request,{"$ref":"#/components/schemas/ValidateDocument"},self._api)
        expected={"expected_target_version":case["input"]["version"],
                  "content_hash":case["input"]["content_hash"]}
        if request!=expected: raise ContractError("request_binding")
        if case.get("fault")=="timeout": raise TimeoutError("synthetic_timeout")
        return case["status"],deepcopy(case["response"])

    def check_response(self,status,response):
        name="ValidationResult" if status==200 else "Failure"
        if status==200:
            if type(response) is not dict or set(response)!={"data","meta"}:
                raise ContractError("response_envelope")
            if set(response["data"])!={"validation_id","result","errors"}:
                raise ContractError("response_fields")
            check(response["data"],{"$ref":"#/components/schemas/"+name},self._api)
            check(response["meta"],{"$ref":"#/components/schemas/Meta"},self._api)
            if not response["data"]["validation_id"] or not response["meta"]["request_id"]:
                raise ContractError("response_identifier")
            if response["data"]["result"]=="passed" and response["data"]["errors"]:
                raise ContractError("contradictory_result")
            if response["data"]["result"]=="failed" and not response["data"]["errors"]:
                raise ContractError("failed_without_issue")
        else:
            check(response,{"$ref":"#/components/schemas/"+name},self._api)

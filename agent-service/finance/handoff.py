"""수신자 구현을 위한 제안 mapping. 호출 기능은 없다."""
from .schema_guard import document,require


def verification_request(candidate):
    require(candidate['kind']=='VERIFICATION' and candidate['status']=='CANDIDATE_ONLY','HANDOFF_KIND_INVALID')
    ref=document(candidate['document_reference'])
    return {'operation_id':'B18','path':'/api/v1/documents/'+ref['document_version_id']+'/validations',
            'body':{'expected_target_version':ref['target_version'],'content_hash':ref['content_hash']},
            'executed':False}

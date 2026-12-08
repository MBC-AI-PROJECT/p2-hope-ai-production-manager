"""페이지 완전성과 문서 최신성을 검증한다."""
from .schema_guard import document, require, scope


def read_pages(call, operation):
    result, cursors, ids = [], set(), set()
    cursor = None
    key = {'B27': 'payment_id', 'B31': 'document_version_id', 'B21': 'approval_id'}[operation]
    for _ in range(100):
        marker = cursor or 'FIRST'
        require(marker not in cursors, 'CURSOR_LOOP', 'UNKNOWN')
        cursors.add(marker)
        page = call(operation, cursor=cursor)
        require(len(page['items']) <= 100, 'PAGE_LIMIT', 'UNKNOWN')
        for row in page['items']:
            require(row[key] not in ids, 'DUPLICATE_LIST_ID')
            ids.add(row[key]); result.append(row)
        cursor = page['next_cursor']
        if cursor is None:
            return result
    require(False, 'PAGE_INCOMPLETE', 'UNKNOWN')


def latest_invoice(rows, request):
    for row in rows:
        scope(row, request['project_id'], request['contract_id'])
    groups = {r['target_id'] for r in rows}
    require(len(groups) <= 1, 'MULTIPLE_FINAL_INVOICES')
    if not rows:
        require(request['invoice_reference'] is None, 'DOCUMENT_NOT_FOUND', 'BLOCKED')
        return None
    versions = [r['target_version'] for r in rows]
    require(len(versions) == len(set(versions)), 'AMBIGUOUS_VERSION')
    latest = max(rows, key=lambda r: r['target_version'])
    require(latest['status'] != 'superseded', 'LATEST_DOCUMENT_UNPROVEN', 'UNKNOWN')
    if request['invoice_reference'] is not None:
        require(document(latest) == request['invoice_reference'], 'STALE_OR_MIXED_DOCUMENT', 'BLOCKED')
    return latest

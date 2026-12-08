import unittest
from experiments.communication_bert.core import reviewed_rows, row_hash
from test_contracts import row


def approved(r):
    return dict(r, source_sha256=row_hash(r),review_status='approved',approved_label='question',
                reviewer='김형석',reviewed_at='2026-12-08T12:00:00+09:00',review_notes='fictional unit-test approval only')


class ReviewTests(unittest.TestCase):
    def test_approved_corrected_label_is_consumed(self):
        r=row()
        v=dict(approved(r),approved_label='unclear')
        self.assertEqual(reviewed_rows([r],[v])[0]['label'],'unclear')

    def test_modified_text_stales_review(self):
        r=row(); v=approved(r)
        r['text']='When can you deliver?'
        with self.assertRaisesRegex(ValueError,'STALE_REVIEW'):
            reviewed_rows([r],[v])

    def test_edited_csv_source_stales_review(self):
        r=row(); v=dict(approved(r),text='Changed CSV text')
        with self.assertRaisesRegex(ValueError,'STALE_REVIEW'):
            reviewed_rows([r],[v])

    def test_bad_reviewer_timestamp_or_label_blocks(self):
        r=row()
        for patch in [dict(reviewer=''),dict(reviewed_at='today'),dict(reviewed_at='2026-12-08T12:00:00'),
                      dict(approved_label='no_response'),dict(review_status='pending')]:
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                reviewed_rows([r],[dict(approved(r),**patch)])

    def test_duplicate_review_id_blocks(self):
        a=row(); b=row('s2',family='f2',text='설명 부탁합니다.')
        with self.assertRaises(ValueError):
            reviewed_rows([a,b],[approved(a),approved(a)])

    def test_other_reviewer_cannot_approve(self):
        r=row()
        with self.assertRaisesRegex(ValueError,'REVIEW_REQUIRED'):
            reviewed_rows([r],[dict(approved(r),reviewer='someone else')])

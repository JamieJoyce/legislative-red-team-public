"""Accounts: sign-in by emailed link (roadmap M2 step 7; D167, D168, D169)."""
import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import accounts  # noqa: E402
import mailer  # noqa: E402


class Outbox(object):
    def __init__(self):
        self.sent = []

    def __call__(self, to, subject, body):
        self.sent.append((to, subject, body))

    def token(self):
        body = self.sent[-1][2]
        return body.split('/sign-in?token=')[1].split()[0]


def signed_in_with(store, outbox, email='Reader@Example.org', next_path='/analyze'):
    accounts.request_link(store, email, next_path, 'https://app.example', outbox)
    return accounts.redeem(store, outbox.token())


class Links(unittest.TestCase):

    def setUp(self):
        self.store, self.outbox = accounts.MemoryAccounts(), Outbox()

    def test_a_link_signs_in_once_and_makes_the_account(self):
        account, session, next_path = signed_in_with(self.store, self.outbox)
        self.assertEqual(account['email'], 'reader@example.org')
        self.assertEqual(next_path, '/analyze')
        self.assertEqual(accounts.signed_in(self.store, session)['id'], account['id'])
        with self.assertRaises(accounts.Refused) as used:
            accounts.redeem(self.store, self.outbox.token())
        self.assertEqual(used.exception.reason, 'link_not_valid')

    def test_the_email_says_how_long_the_link_works_and_who_it_is_from(self):
        accounts.request_link(self.store, 'a@b.org', '/analyze', 'https://app.example/', self.outbox)
        to, subject, body = self.outbox.sent[-1]
        self.assertEqual((to, subject), ('a@b.org', 'Your sign-in link'))
        self.assertIn('https://app.example/sign-in?token=', body)
        self.assertIn('works once, for 15 minutes', body)
        self.assertEqual(mailer.message('a@b.org', 's', 'b')['From'],
                         'Legislative Red Team <no-reply@societylibrary.com>')

    def test_only_the_hash_of_a_token_is_kept(self):
        accounts.request_link(self.store, 'a@b.org', '/analyze', 'https://x', self.outbox)
        token = self.outbox.token()
        self.assertNotIn(token, self.store.links)
        self.assertIn(accounts.token_hash(token), self.store.links)

    def test_an_old_link_does_not_sign_in(self):
        accounts.request_link(self.store, 'a@b.org', '/analyze', 'https://x', self.outbox)
        for link in self.store.links.values():
            link['expires'] = accounts.now() - datetime.timedelta(seconds=1)
        with self.assertRaises(accounts.Refused):
            accounts.redeem(self.store, self.outbox.token())

    def test_the_same_address_is_the_same_account(self):
        first = signed_in_with(self.store, self.outbox, 'a@b.org')[0]
        second = signed_in_with(self.store, self.outbox, ' A@B.ORG ')[0]
        self.assertEqual(first['id'], second['id'])

    def test_too_many_links_in_an_hour_are_refused(self):
        for _ in range(accounts.LINKS_PER_HOUR):
            accounts.request_link(self.store, 'a@b.org', '/analyze', 'https://x', self.outbox)
        with self.assertRaises(accounts.Refused) as refused:
            accounts.request_link(self.store, 'a@b.org', '/analyze', 'https://x', self.outbox)
        self.assertEqual(refused.exception.reason, 'too_many_links')

    def test_too_many_links_to_all_addresses_in_an_hour_are_refused(self):
        for n in range(accounts.ALL_LINKS_PER_HOUR):
            accounts.request_link(self.store, 'r%d@b.org' % n, '/analyze', 'https://x', self.outbox)
        with self.assertRaises(accounts.Refused) as refused:
            accounts.request_link(self.store, 'new@b.org', '/analyze', 'https://x', self.outbox)
        self.assertEqual(refused.exception.reason, 'too_many_links')
        self.assertEqual(len(self.outbox.sent), accounts.ALL_LINKS_PER_HOUR)

    def test_one_requester_cannot_use_up_every_readers_allowance(self):
        for n in range(accounts.CLIENT_LINKS_PER_HOUR):
            accounts.request_link(self.store, 's%d@b.org' % n, '/analyze', 'https://x', self.outbox,
                                  '203.0.113.9')
        with self.assertRaises(accounts.Refused) as refused:
            accounts.request_link(self.store, 'more@b.org', '/analyze', 'https://x', self.outbox,
                                  '203.0.113.9')
        self.assertEqual(refused.exception.reason, 'too_many_links')
        self.assertLess(accounts.CLIENT_LINKS_PER_HOUR, accounts.ALL_LINKS_PER_HOUR)
        # Another reader, on another connection, still gets a link.
        accounts.request_link(self.store, 'other@b.org', '/analyze', 'https://x', self.outbox,
                              '198.51.100.4')
        self.assertEqual(self.outbox.sent[-1][0], 'other@b.org')

    def test_a_bad_address_is_refused_before_anything_is_sent(self):
        with self.assertRaises(accounts.Refused):
            accounts.request_link(self.store, 'not an address', '/analyze', 'https://x', self.outbox)
        self.assertEqual(self.outbox.sent, [])

    def test_signing_out_ends_the_session(self):
        session = signed_in_with(self.store, self.outbox)[1]
        accounts.sign_out(self.store, session)
        self.assertIsNone(accounts.signed_in(self.store, session))

    def test_an_expired_session_is_not_signed_in(self):
        session = signed_in_with(self.store, self.outbox)[1]
        for s in self.store.sessions.values():
            s['expires'] = accounts.now() - datetime.timedelta(seconds=1)
        self.assertIsNone(accounts.signed_in(self.store, session))

    def test_after_signing_in_the_reader_returns_only_to_this_site(self):
        self.assertEqual(accounts.safe_next('/analyze?x=1'), '/analyze?x=1')
        for bad in ('https://evil.example', '//evil.example', '', 'analyze', '/\\evil'):
            self.assertEqual(accounts.safe_next(bad), '/analyze')


class DraftTitles(unittest.TestCase):

    def test_the_short_title_names_the_draft(self):
        self.assertEqual(accounts.draft_title(
            'A BILL\nTo do it.\nSECTION 1. SHORT TITLE.\nThis Act may be cited as the '
            '"Plain Rules Act".'), 'Plain Rules Act')

    def test_otherwise_its_first_line(self):
        self.assertEqual(accounts.draft_title('A BILL\n\nTo require summaries.'),
                         'To require summaries.')
        self.assertEqual(accounts.draft_title(''), 'Untitled draft')


class Mail(unittest.TestCase):

    def test_a_missing_password_is_a_plain_refusal_with_no_secret(self):
        saved = os.environ.pop('LRT_MAIL_PASSWORD', None)
        real = mailer.keys.read
        mailer.keys.read = lambda name: (_ for _ in ()).throw(KeyError('mail is not set'))
        try:
            with self.assertRaises(mailer.NotSent):
                mailer.smtp_send('a@b.org', 's', 'b')
        finally:
            mailer.keys.read = real
            if saved is not None:
                os.environ['LRT_MAIL_PASSWORD'] = saved


if __name__ == '__main__':
    unittest.main()

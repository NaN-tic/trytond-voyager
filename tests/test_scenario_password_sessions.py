import unittest
from datetime import datetime, timedelta
from http.cookies import SimpleCookie
from unittest.mock import patch

from proteus import Model
from trytond.pool import Pool
from trytond.tests.test_tryton import drop_db
from trytond.tests.tools import activate_modules
from trytond.transaction import Transaction
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request, Response


class TestPasswordSessions(unittest.TestCase):

    def setUp(self):
        drop_db()
        super().setUp()

    def tearDown(self):
        drop_db()
        super().tearDown()

    def test(self):
        config = activate_modules('voyager')
        Site = Model.get('www.site')
        Session = Model.get('www.session')
        User = Model.get('res.user')
        WebUser = Model.get('web.user')
        with patch.object(Pool(config.database_name).get('www.site').type,
                'selection', [('test', 'Test')]):
            site = Site(name='Site', type='test', url='https://example.com')
            site.save()

        user = User(name='Reader', login='reader', password='First-password-1')
        user.save()
        account = WebUser(email='reader@example.com', password='First-password-1')
        account.save()
        other = WebUser(email='other@example.com')
        other.save()

        def session(key, system_user=None, web_user=None):
            Session(site=site, session_id=key, system_user=system_user,
                user=web_user, expiration_date=datetime.now() + timedelta(days=1)).save()

        def keys():
            return {s.session_id for s in Session.find()}

        session('anonymous')
        session('other', web_user=other)
        session('web-browser', web_user=account)
        session('system-browser', system_user=user)
        session('system-mobile', system_user=user)
        session('both', system_user=user, web_user=account)

        user.password = 'New-password-2'
        user.save()
        self.assertEqual(keys(), {'anonymous', 'other', 'web-browser'})

        session('system-browser', system_user=user)
        session('both', system_user=user, web_user=account)
        account.password = None
        account.save()
        self.assertEqual(keys(), {'anonymous', 'other', 'system-browser'})

        # A change made from the current browser returns an anonymous cookie.
        pool = Pool(config.database_name)
        Website = pool.get('www.site')
        request = Request(EnvironBuilder(headers={
                    'Cookie': 'session_id=system-browser'}).get_environ())

        def change_password(component):
            current = component.session.system_user
            current.password = None
            current.save()
            return Response('Password removed')

        with Transaction().start(config.database_name, 0), \
                patch.object(Website, 'match_request', return_value=(
                        'Component', {}, None, {}, 'en', None)), \
                patch.object(Website, 'get_cache', return_value=None), \
                patch.object(pool.get('Component'), 'render', change_password):
            response = Website.dispatch('test', site.id, request, user_id=config.user)
            self.assertEqual(response.get_data(as_text=True), 'Password removed')
            cookie = SimpleCookie(response.headers['Set-Cookie'])
            new_key = cookie['session_id'].value
            SessionModel = pool.get('www.session')
            new_session, = SessionModel.search([('session_id', '=', new_key)])
            self.assertIsNone(new_session.user)
            self.assertIsNone(new_session.system_user)
            self.assertFalse(SessionModel.search([('session_id', '=', 'system-browser')]))

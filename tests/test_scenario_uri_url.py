import unittest

from proteus import Model
from trytond.pool import Pool
from trytond.tests.test_tryton import drop_db
from trytond.tests.tools import activate_modules
from trytond.transaction import Transaction


class TestURIURL(unittest.TestCase):

    def setUp(self):
        drop_db()
        super().setUp()

    def tearDown(self):
        drop_db()
        super().tearDown()

    def test(self):
        config = activate_modules('voyager')
        URI = Model.get('www.uri')
        self.assertIn('url', URI._fields)

        pool = Pool(config.database_name)
        Site = pool.get('www.site')
        URI = pool.get('www.uri')
        with Transaction().start(
                config.database_name, config.user, context=config.context):
            site = Site(name='Shop', url='example.com/')
            uri = URI(site=site, uri='products/wine')

            self.assertEqual(
                uri.get_url('url'),
                'http://example.com/products/wine')

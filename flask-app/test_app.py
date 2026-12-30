# Run in this folder with: python -m unittest
import unittest
from unittest.mock import Mock, patch

import requests

import app as cuvelit


def reply(*jobs):
    return Mock(json=lambda: {'success': True, 'data': list(jobs)})


class IndexTest(unittest.TestCase):
    def setUp(self):
        cuvelit.cache.update(jobs=None, expires=0)
        cuvelit.app.logger.disabled = True
        self.client = cuvelit.app.test_client()

    def test_only_web_links_and_one_upstream_call(self):
        jobs = reply(
            {'title': '<b>Dev</b>', 'redirectLink': 'https://example.com/job'},
            {'title': 'Bad', 'redirectLink': ' JavaScript:alert(1)'},
        )
        with patch.object(cuvelit.requests, 'get', return_value=jobs) as get:
            html = self.client.get('/').text
            self.client.get('/')
        get.assert_called_once_with(cuvelit.API_URL, timeout=5)
        self.assertIn('href="https://example.com/job"', html)
        self.assertIn('&lt;b&gt;Dev&lt;/b&gt;', html)
        self.assertNotIn('alert(1)', html)
        self.assertEqual(html.count('Apply Now'), 1)

    def test_failure_is_cached_and_old_jobs_stay(self):
        with patch.object(cuvelit.requests, 'get', side_effect=requests.Timeout) as get:
            self.assertEqual(self.client.get('/').status_code, 502)
            self.assertEqual(self.client.get('/').status_code, 502)
            get.assert_called_once()

            cuvelit.cache.update(jobs=[{'title': 'Old job'}], expires=0)
            self.assertIn('Old job', self.client.get('/').text)


if __name__ == '__main__':
    unittest.main()

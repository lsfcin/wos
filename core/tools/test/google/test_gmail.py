# T1 gmail: a search reaches read mail too, and `read` hands back the whole body, never the preview. No network.
import base64

import gmail_fetch


def _raw(msg_id, body):
    data = base64.urlsafe_b64encode(body.encode()).decode()
    return {'id': msg_id, 'snippet': body[:10], 'payload': {
        'mimeType': 'text/plain', 'body': {'data': data},
        'headers': [{'name': 'From', 'value': 'a@x'}, {'name': 'Subject', 'value': 'Banca'}]}}


class _Service:
    def __init__(self, store):
        self.store, self.q = store, None

    def users(self):
        return self

    def messages(self):
        return self

    def list(self, userId, q, maxResults):
        self.q = q
        return _Exec({'messages': [{'id': i} for i in self.store]})

    def get(self, userId, id, format):
        return _Exec(self.store[id])


class _Exec:
    def __init__(self, value):
        self.value = value

    def execute(self):
        return self.value


def test_search_sends_the_query_as_given_and_adds_no_unread_filter(monkeypatch):
    svc = _Service({'m1': _raw('m1', 'oi')})
    monkeypatch.setattr(gmail_fetch, 'get_service', lambda alias: svc)
    out = gmail_fetch.search('ufrpe', 'from:any banca')
    assert svc.q == 'from:any banca'
    assert out[0]['subject'] == 'Banca' and out[0]['alias'] == 'ufrpe'


def test_fetch_stays_unread_only(monkeypatch):
    svc = _Service({})
    monkeypatch.setattr(gmail_fetch, 'get_service', lambda alias: svc)
    gmail_fetch.fetch('ufrpe', since_days=3)
    assert svc.q == 'is:unread newer_than:3d'


def test_read_returns_the_whole_body(monkeypatch):
    long = 'x' * 2000
    monkeypatch.setattr(gmail_fetch, 'get_service', lambda alias: _Service({'m1': _raw('m1', long)}))
    e = gmail_fetch.read('ufrpe', 'm1')
    assert e['body'] == long and 'body_preview' not in e

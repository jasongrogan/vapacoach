import uuid

from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from .models import CoachingSession


def payload(**kw):
    d = {
        'client_uuid': str(uuid.uuid4()).upper(),
        'coaching_type': '10m Air Pistol', 'skill_level': 'Beginner',
        'date': '2026-12-05T18:30:00Z', 'duration_minutes': 60,
        'location': 'MISC Range 1', 'attendee_count': 5, 'notes': 'n',
        'topics_covered': ['Grip'], 'attendees': [{'name': 'Sam', 'note': ''}],
        'source': 'api',
    }
    d.update(kw)
    return d


class ApiTests(TestCase):
    def setUp(self):
        cache.clear()  # reset throttle counters
        self.u1 = User.objects.create_user('coach1', 'a@x.com', 'pw12345!', first_name='Jane', last_name='Coach')
        self.u2 = User.objects.create_user('coach2', 'b@x.com', 'pw12345!')
        self.c = APIClient()

    def auth(self, user='coach1'):
        r = self.c.post('/api/auth/token/', {'username': user, 'password': 'pw12345!'}, format='json')
        self.c.credentials(HTTP_AUTHORIZATION='Token ' + r.json()['token'])

    def test_token_valid(self):
        r = self.c.post('/api/auth/token/', {'username': 'coach1', 'password': 'pw12345!'}, format='json')
        self.assertEqual(r.status_code, 200)
        j = r.json()
        self.assertTrue(j['token'])
        self.assertEqual(j['coach']['full_name'], 'Jane Coach')
        self.assertFalse(j['coach']['is_head_of_coaching'])

    def test_token_invalid(self):
        r = self.c.post('/api/auth/token/', {'username': 'coach1', 'password': 'bad'}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json(), {'detail': 'Invalid username or password.'})

    def test_me(self):
        self.auth()
        r = self.c.get('/api/me/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['username'], 'coach1')
        self.assertEqual(r.json()['club'], '')

    def test_unauth(self):
        self.assertEqual(self.c.get('/api/me/').status_code, 401)
        self.assertEqual(self.c.get('/api/sessions/').status_code, 401)
        self.assertEqual(self.c.post('/api/sessions/', payload(), format='json').status_code, 401)

    def test_create_then_upsert(self):
        self.auth()
        p = payload()
        r = self.c.post('/api/sessions/', p, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['client_uuid'], p['client_uuid'].lower())
        self.assertEqual(r.json()['coach'], 'coach1')
        self.assertEqual(r.json()['date'], '2026-12-05T18:30:00Z')
        p['notes'] = 'changed'
        p['attendees'] = [{'name': 'A'}, {'name': 'B'}]
        r = self.c.post('/api/sessions/', p, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(CoachingSession.objects.count(), 1)
        s = CoachingSession.objects.get()
        self.assertEqual(s.notes, 'changed')
        self.assertEqual(s.attendees.count(), 2)

    def test_list_isolation_and_detail(self):
        self.auth('coach1')
        p1 = payload()
        self.c.post('/api/sessions/', p1, format='json')
        self.auth('coach2')
        p2 = payload()
        self.c.post('/api/sessions/', p2, format='json')
        r = self.c.get('/api/sessions/').json()
        self.assertEqual(r['count'], 1)
        self.assertEqual(r['results'][0]['client_uuid'], p2['client_uuid'].lower())
        self.assertEqual(self.c.get('/api/sessions/%s/' % p2['client_uuid']).status_code, 200)
        self.assertEqual(self.c.get('/api/sessions/%s/' % p1['client_uuid']).status_code, 404)

    def test_same_uuid_different_coaches(self):
        p = payload()
        self.auth('coach1')
        self.assertEqual(self.c.post('/api/sessions/', p, format='json').status_code, 201)
        self.auth('coach2')
        self.assertEqual(self.c.post('/api/sessions/', p, format='json').status_code, 201)
        self.assertEqual(CoachingSession.objects.count(), 2)

    def test_invalid_type(self):
        self.auth()
        r = self.c.post('/api/sessions/', payload(coaching_type='Underwater Chess'), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('coaching_type', r.json())


class DashboardTests(TestCase):
    def setUp(self):
        self.coach = User.objects.create_user('coach1', password='pw12345!')
        self.staff = User.objects.create_user('boss', password='pw12345!', is_staff=True)
        CoachingSession.objects.create(
            coach=self.coach, client_uuid=uuid.uuid4(), coaching_type='10m Air Pistol',
            skill_level='Beginner', date='2026-12-05T08:00:00Z', duration_minutes=90,
            attendee_count=4)

    def test_dashboard_forbidden_for_coach(self):
        self.client.login(username='coach1', password='pw12345!')
        self.assertEqual(self.client.get('/members/dashboard/').status_code, 403)
        self.assertEqual(self.client.get('/members/dashboard/export.csv').status_code, 403)

    def test_dashboard_anonymous_redirects(self):
        self.assertEqual(self.client.get('/members/dashboard/').status_code, 302)

    def test_dashboard_staff_ok(self):
        self.client.login(username='boss', password='pw12345!')
        r = self.client.get('/members/dashboard/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['total_sessions'], 1)
        self.assertEqual(r.context['total_hours'], 1.5)
        r = self.client.get('/members/dashboard/?from=2027-01-01')
        self.assertEqual(r.context['total_sessions'], 0)

    def test_head_group_member_ok(self):
        g = Group.objects.create(name='Head of Coaching')
        self.coach.groups.add(g)
        self.client.login(username='coach1', password='pw12345!')
        self.assertEqual(self.client.get('/members/dashboard/').status_code, 200)

    def test_csv_staff(self):
        self.client.login(username='boss', password='pw12345!')
        r = self.client.get('/members/dashboard/export.csv')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'text/csv')
        self.assertIn('coach1', r.content.decode())

    def test_dashboard_new_context_and_charts(self):
        import json
        self.client.login(username='boss', password='pw12345!')
        r = self.client.get('/members/dashboard/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['active_coaches'], 1)
        self.assertEqual(r.context['avg_attendees'], 4.0)
        self.assertEqual(r.context['avg_minutes'], 90)
        charts = json.loads(json.dumps(r.context['charts']))
        self.assertEqual(set(charts), {'months', 'types', 'coaches', 'skills'})
        self.assertEqual(charts['months']['labels'], ['2026-12'])
        self.assertEqual(charts['coaches']['labels'], ['coach1'])
        html = r.content.decode()
        self.assertIn('id="chart-data"', html)
        self.assertIn('id="chart-months"', html)
        self.assertIn('coaching/chart.umd.min.js', html)
        self.assertIn('/members/dashboard/coach/coach1/', html)

    def test_dashboard_empty_range_zero_averages(self):
        self.client.login(username='boss', password='pw12345!')
        r = self.client.get('/members/dashboard/?from=2027-01-01')
        self.assertEqual(r.context['avg_attendees'], 0)
        self.assertEqual(r.context['avg_minutes'], 0)
        self.assertEqual(r.context['charts']['months']['labels'], [])

    def test_coach_detail(self):
        self.client.login(username='boss', password='pw12345!')
        r = self.client.get('/members/dashboard/coach/coach1/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['total_sessions'], 1)
        self.assertEqual(len(r.context['recent']), 1)
        self.assertIn('id="chart-data"', r.content.decode())
        self.assertEqual(self.client.get('/members/dashboard/coach/nobody/').status_code, 404)
        r = self.client.get('/members/dashboard/coach/coach1/?from=2027-01-01')
        self.assertEqual(r.context['total_sessions'], 0)

    def test_coach_detail_gating(self):
        self.assertEqual(self.client.get('/members/dashboard/coach/coach1/').status_code, 302)
        self.client.login(username='coach1', password='pw12345!')
        self.assertEqual(self.client.get('/members/dashboard/coach/coach1/').status_code, 403)
        self.assertEqual(self.client.get('/members/dashboard/coach/boss/').status_code, 403)

    def test_chart_json_escapes_script_injection(self):
        evil = User.objects.create_user('x</script><b>', password='pw12345!')
        CoachingSession.objects.create(
            coach=evil, client_uuid=uuid.uuid4(), coaching_type='Rifle', skill_level='Beginner',
            date='2026-12-06T08:00:00Z', duration_minutes=30, attendee_count=1)
        self.client.login(username='boss', password='pw12345!')
        html = self.client.get('/members/dashboard/').content.decode()
        self.assertNotIn('x</script><b>', html)

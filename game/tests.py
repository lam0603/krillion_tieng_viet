import asyncio
import time
from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.test import SimpleTestCase, TransactionTestCase
from config.asgi import application
from .consumers import normalize, match_answer, find_hint
from .models import Room, Topic

class MatchingTests(SimpleTestCase):
    def test_accent_setting_and_aliases(self):
        answers = [['Hà Nội', 'Thủ đô Hà Nội'], ['Đà Nẵng']]
        self.assertEqual(match_answer('  HA NOI  ', answers, False), 0)
        self.assertIsNone(match_answer('Ha Noi', answers, True))
        self.assertEqual(match_answer('HÀ NỘI', answers, True), 0)
        self.assertEqual(match_answer('da nang', answers, False), 1)
        self.assertEqual(normalize('  Hà   Nội! '), 'ha noi')
        ambiguous = [['Dứa'], ['Dừa']]
        self.assertIsNone(match_answer('dua', ambiguous, False))
        self.assertEqual(match_answer('dứa', ambiguous, False), 0)
        self.assertEqual(match_answer('dừa', ambiguous, False), 1)

    def test_hint_skips_used_and_ambiguous(self):
        self.assertEqual(find_hint('thanh longg', [['Thanh long'], ['Chuối']], [], False), 'Thanh long')
        self.assertIsNone(find_hint('thanh longg', [['Thanh long']], [0], False))

class MultiplayerTests(TransactionTestCase):
    def test_equivalent_legacy_answers_are_not_counted_twice(self):
        topic = Topic.objects.create(title='Phòng ngủ', answers=[['Vỏ gối'], ['Áo gối'], ['Giường']])
        Room.objects.create(code='ALIAS2', settings={'seconds': 30, 'lives': 2, 'hint_chance': 100, 'strict_accents': True, 'topics': [topic.id]}, state={'phase':'waiting', 'host':'host-secret', 'players':[{'token':'host-secret','name':'An','lives':2}], 'used':[], 'topic_order':[], 'topic_index':0, 'turn':None, 'deadline':None, 'message':''})
        async_to_sync(self.play_equivalent_answers)()

    async def play_equivalent_answers(self):
        headers = [(b'origin', b'http://localhost')]
        host = WebsocketCommunicator(application, '/ws/room/ALIAS2/', headers=headers)
        guest = WebsocketCommunicator(application, '/ws/room/ALIAS2/', headers=headers)
        self.assertTrue((await host.connect())[0]); self.assertTrue((await guest.connect())[0])
        await host.send_json_to({'type':'join','token':'host-secret'})
        await host.receive_json_from(); await host.receive_json_from()
        await guest.send_json_to({'type':'join','name':'Bình'})
        await guest.receive_json_from(); await guest.receive_json_from(); await host.receive_json_from()
        await host.send_json_to({'type':'start'})
        await host.receive_json_from(); await guest.receive_json_from()
        await host.send_json_to({'type':'answer', 'text':'áo gối'})
        state = await host.receive_json_from(); await guest.receive_json_from()
        self.assertEqual(state['state']['used_answers'], ['Vỏ gối'])
        await guest.send_json_to({'type':'answer', 'text':'vỏ gối'})
        error = await guest.receive_json_from()
        self.assertEqual(error['type'], 'answer_error')
        self.assertIn('đã được dùng', error['message'])
        await guest.send_json_to({'type':'answer', 'text':'giường'})
        await host.receive_json_from(); result = await guest.receive_json_from()
        self.assertEqual(result['state']['players'][1]['progress'], 1)
        await host.disconnect(); await guest.disconnect()

    def test_turn_answer_and_timeout(self):
        topic = Topic.objects.create(title='Trái cây', answers=[['Thanh long'], ['Chuối']])
        Room.objects.create(code='ABC234', settings={'seconds': 1, 'lives': 2, 'hint_chance': 100, 'strict_accents': False, 'topics': [topic.id]}, state={'phase':'waiting', 'host':'host-secret', 'players':[{'token':'host-secret','name':'An','lives':2}], 'used':[], 'topic_order':[], 'topic_index':0, 'turn':None, 'deadline':None, 'message':''})
        async_to_sync(self.play)()

    async def play(self):
        host = WebsocketCommunicator(application, '/ws/room/ABC234/', headers=[(b'origin', b'http://localhost')])
        guest = WebsocketCommunicator(application, '/ws/room/ABC234/', headers=[(b'origin', b'http://localhost')])
        self.assertTrue((await host.connect())[0]); self.assertTrue((await guest.connect())[0])
        await host.send_json_to({'type':'join','token':'host-secret'})
        self.assertEqual((await host.receive_json_from())['type'], 'joined')
        await host.receive_json_from()
        await guest.send_json_to({'type':'join','name':'Bình'})
        self.assertEqual((await guest.receive_json_from())['type'], 'joined')
        await guest.receive_json_from(); await host.receive_json_from()
        await host.send_json_to({'type':'start'})
        started = await host.receive_json_from(); await guest.receive_json_from()
        self.assertEqual(started['state']['phase'], 'playing')
        self.assertNotIn('host-secret', str(started))
        await host.send_json_to({'type':'answer', 'text':'sai'})
        self.assertEqual((await host.receive_json_from())['type'], 'answer_error')
        await host.send_json_to({'type':'hint', 'text':'thanh longg'})
        self.assertEqual((await host.receive_json_from())['value'], 'Thanh long')
        await host.send_json_to({'type':'answer', 'text':'thanh long'})
        answered = await host.receive_json_from(); await guest.receive_json_from()
        self.assertEqual(answered['state']['used_answers'], ['Thanh long'])
        self.assertEqual(answered['state']['event']['kind'], 'correct')
        await guest.send_json_to({'type':'answer', 'text':'thanh long'})
        self.assertEqual((await guest.receive_json_from())['type'], 'answer_error')
        self.assertNotEqual(answered['state']['turn'], answered['you'])
        expired = await host.receive_json_from(timeout=3); await guest.receive_json_from(timeout=3)
        self.assertEqual(expired['state']['players'][1]['lives'], 1)
        self.assertEqual(expired['state']['event']['kind'], 'timeout')
        self.assertEqual(expired['state']['turn'], expired['you'])
        await host.disconnect(); await guest.disconnect()

class BirdRegionalPlayTests(TransactionTestCase):
    def test_real_seeded_bird_bank_accepts_names_and_blocks_repeats(self):
        from django.core.management import call_command
        call_command('seed_topics', verbosity=0)
        topic = Topic.objects.get(title='Kể tên một loài chim')
        Room.objects.create(code='BIRD23', settings={'seconds': 60, 'lives': 3, 'hint_chance': 100, 'strict_accents': True, 'topics': [topic.id]}, state={'phase':'waiting', 'host':'host-bird', 'players':[{'token':'host-bird','name':'An','lives':3}], 'used':[], 'topic_order':[], 'topic_index':0, 'turn':None, 'deadline':None, 'message':''})
        async_to_sync(self.play)()

    async def play(self):
        headers = [(b'origin', b'http://localhost')]
        host = WebsocketCommunicator(application, '/ws/room/BIRD23/', headers=headers)
        guest = WebsocketCommunicator(application, '/ws/room/BIRD23/', headers=headers)
        self.assertTrue((await host.connect())[0]); self.assertTrue((await guest.connect())[0])
        await host.send_json_to({'type':'join','token':'host-bird'})
        await host.receive_json_from(); await host.receive_json_from()
        await guest.send_json_to({'type':'join','name':'Bình'})
        await guest.receive_json_from(); await guest.receive_json_from(); await host.receive_json_from()
        await host.send_json_to({'type':'start'})
        await host.receive_json_from(); await guest.receive_json_from()
        await host.send_json_to({'type':'answer', 'text':'tu hú'})
        first = await host.receive_json_from(); await guest.receive_json_from()
        self.assertIn('Chim tu hú', first['state']['used_answers'])
        await guest.send_json_to({'type':'answer', 'text':'chim tu hú'})
        error = await guest.receive_json_from()
        self.assertIn('đã được dùng', error['message'])
        await guest.send_json_to({'type':'answer', 'text':'vịt xiêm'})
        await host.receive_json_from(); second = await guest.receive_json_from()
        self.assertIn('Ngan', second['state']['used_answers'])
        await host.send_json_to({'type':'answer', 'text':'ngan'})
        error = await host.receive_json_from()
        self.assertIn('đã được dùng', error['message'])
        await host.send_json_to({'type':'answer', 'text':'cu ngói'})
        third = await host.receive_json_from(); await guest.receive_json_from()
        self.assertIn('Chim cu ngói', third['state']['used_answers'])
        await host.disconnect(); await guest.disconnect()

class TopicRotationPlayTests(TransactionTestCase):
    def test_timeout_changes_topic_and_restores_history_on_return(self):
        first = Topic.objects.create(title='Hết giờ A', answers=[[f'A{i}'] for i in range(12)])
        second = Topic.objects.create(title='Hết giờ B', answers=[[f'B{i}'] for i in range(12)])
        Room.objects.create(code='CLOCK2', settings={'seconds':1, 'lives':3, 'hint_chance':0, 'strict_accents':True, 'mode':'endless', 'topics':[first.id, second.id]}, state={'phase':'waiting', 'host':'h', 'players':[{'token':'h','name':'An','lives':3}], 'used':[], 'topic_order':[], 'topic_index':0, 'turn':None, 'deadline':None, 'message':''})
        async_to_sync(self.play_timeouts)()

    async def play_timeouts(self):
        headers = [(b'origin', b'http://localhost')]
        host = WebsocketCommunicator(application, '/ws/room/CLOCK2/', headers=headers)
        guest = WebsocketCommunicator(application, '/ws/room/CLOCK2/', headers=headers)
        self.assertTrue((await host.connect())[0]); self.assertTrue((await guest.connect())[0])
        await host.send_json_to({'type':'join','token':'h'}); await host.receive_json_from(); await host.receive_json_from()
        await guest.send_json_to({'type':'join','name':'Bình'}); await guest.receive_json_from(); await guest.receive_json_from(); await host.receive_json_from()
        await host.send_json_to({'type':'start'})
        start = await host.receive_json_from(); await guest.receive_json_from()
        first_topic = start['state']['topic']
        prefix = 'A' if first_topic == 'Hết giờ A' else 'B'
        await host.send_json_to({'type':'answer', 'text':f'{prefix}0'})
        await host.receive_json_from(); await guest.receive_json_from()
        switched = await host.receive_json_from(timeout=3); await guest.receive_json_from(timeout=3)
        self.assertNotEqual(switched['state']['topic'], first_topic)
        self.assertEqual(switched['state']['topic_answer_count'], 0)
        self.assertEqual(switched['state']['used_answers'], [])
        returned = await host.receive_json_from(timeout=3); await guest.receive_json_from(timeout=3)
        self.assertEqual(returned['state']['topic'], first_topic)
        self.assertEqual(returned['state']['used_answers'], [f'{prefix}0'])
        self.assertEqual(returned['state']['topic_answer_count'], 0)
        await guest.send_json_to({'type':'answer', 'text':f'{prefix}0'})
        self.assertEqual((await guest.receive_json_from())['type'], 'answer_error')
        await guest.send_json_to({'type':'answer', 'text':f'{prefix}1'})
        accepted = await host.receive_json_from(); await guest.receive_json_from()
        self.assertEqual(accepted['state']['topic_answer_count'], 1)
        self.assertEqual(len(accepted['state']['used_answers']), 2)
        await host.disconnect(); await guest.disconnect()

    def test_wrong_answer_keeps_topic_turn_and_deadline(self):
        first = Topic.objects.create(title='Nhóm một', answers=[[f'A{i}'] for i in range(12)])
        second = Topic.objects.create(title='Nhóm hai', answers=[[f'B{i}'] for i in range(12)])
        Room.objects.create(code='WRONG2', settings={'seconds':60, 'lives':3, 'hint_chance':0, 'strict_accents':True, 'mode':'endless', 'topics':[first.id, second.id]}, state={'phase':'waiting', 'host':'h', 'players':[{'token':'h','name':'An','lives':3}], 'used':[], 'topic_order':[], 'topic_index':0, 'turn':None, 'deadline':None, 'message':''})
        async_to_sync(self.play_wrong_answer)()

    async def play_wrong_answer(self):
        headers = [(b'origin', b'http://localhost')]
        host = WebsocketCommunicator(application, '/ws/room/WRONG2/', headers=headers)
        guest = WebsocketCommunicator(application, '/ws/room/WRONG2/', headers=headers)
        self.assertTrue((await host.connect())[0]); self.assertTrue((await guest.connect())[0])
        await host.send_json_to({'type':'join','token':'h'}); await host.receive_json_from(); await host.receive_json_from()
        await guest.send_json_to({'type':'join','name':'Bình'}); await guest.receive_json_from(); await guest.receive_json_from(); await host.receive_json_from()
        await host.send_json_to({'type':'start'})
        start = await host.receive_json_from(); await guest.receive_json_from()
        old_topic = start['state']['topic']
        old_deadline = start['state']['deadline']
        await host.send_json_to({'type':'answer', 'text':'không có trong kho'})
        self.assertEqual((await host.receive_json_from())['type'], 'answer_error')
        self.assertTrue(await guest.receive_nothing(timeout=.05))
        prefix = 'A' if old_topic == 'Nhóm một' else 'B'
        await host.send_json_to({'type':'answer', 'text':f'{prefix}0'})
        result = await host.receive_json_from(); await guest.receive_json_from()
        self.assertEqual(result['state']['topic'], old_topic)
        self.assertEqual(result['state']['used_answers'], [f'{prefix}0'])
        self.assertEqual(result['state']['topic_answer_count'], 1)
        self.assertEqual(result['state']['players'][0]['lives'], 3)
        self.assertGreaterEqual(result['state']['deadline'], old_deadline)
        await host.disconnect(); await guest.disconnect()

    def test_ten_accepted_answers_rotate_topic_for_both_players(self):
        first = Topic.objects.create(title='Chủ đề A', answers=[[f'A{i}'] for i in range(12)])
        second = Topic.objects.create(title='Chủ đề B', answers=[[f'B{i}'] for i in range(12)])
        Room.objects.create(code='TOPIC2', settings={'seconds':60, 'lives':3, 'hint_chance':0, 'strict_accents':True, 'mode':'endless', 'topics':[first.id, second.id]}, state={'phase':'waiting', 'host':'h', 'players':[{'token':'h','name':'An','lives':3}], 'used':[], 'topic_order':[], 'topic_index':0, 'turn':None, 'deadline':None, 'message':''})
        async_to_sync(self.play)()

    async def play(self):
        headers = [(b'origin', b'http://localhost')]
        host = WebsocketCommunicator(application, '/ws/room/TOPIC2/', headers=headers)
        guest = WebsocketCommunicator(application, '/ws/room/TOPIC2/', headers=headers)
        self.assertTrue((await host.connect())[0]); self.assertTrue((await guest.connect())[0])
        await host.send_json_to({'type':'join','token':'h'}); await host.receive_json_from(); await host.receive_json_from()
        await guest.send_json_to({'type':'join','name':'Bình'}); await guest.receive_json_from(); await guest.receive_json_from(); await host.receive_json_from()
        await host.send_json_to({'type':'start'})
        start = await host.receive_json_from(); await guest.receive_json_from()
        topic = start['state']['topic']
        prefix = 'A' if topic == 'Chủ đề A' else 'B'
        for i in range(10):
            player = host if i % 2 == 0 else guest
            if i == 2:
                await player.send_json_to({'type':'answer', 'text':f'{prefix}0'})
                self.assertEqual((await player.receive_json_from())['type'], 'answer_error')
            await player.send_json_to({'type':'answer', 'text':f'{prefix}{i}'})
            result = await host.receive_json_from(); other = await guest.receive_json_from()
            self.assertEqual(result['state']['topic'], other['state']['topic'])
            if i < 9:
                self.assertEqual(result['state']['topic'], topic)
                self.assertEqual(len(result['state']['used_answers']), i + 1)
            else:
                self.assertNotEqual(result['state']['topic'], topic)
                self.assertEqual(result['state']['used_answers'], [])
                self.assertEqual(result['state']['topic_answer_count'], 0)
        second_prefix = 'B' if prefix == 'A' else 'A'
        for i in range(10):
            player = host if i % 2 == 0 else guest
            await player.send_json_to({'type':'answer', 'text':f'{second_prefix}{i}'})
            result = await host.receive_json_from(); await guest.receive_json_from()
        self.assertEqual(result['state']['topic'], topic)
        self.assertEqual(len(result['state']['used_answers']), 10)
        self.assertEqual(result['state']['topic_answer_count'], 0)
        self.assertNotIn('used_by_topic', result['state'])
        await host.send_json_to({'type':'answer', 'text':f'{prefix}0'})
        self.assertEqual((await host.receive_json_from())['type'], 'answer_error')
        await host.send_json_to({'type':'answer', 'text':f'{prefix}10'})
        result = await host.receive_json_from(); await guest.receive_json_from()
        self.assertEqual(result['state']['topic_answer_count'], 1)
        self.assertEqual(len(result['state']['used_answers']), 11)
        await host.disconnect(); await guest.disconnect()

class RoomValidationTests(TransactionTestCase):
    def test_cloudflare_https_can_create_room_with_csrf(self):
        import json
        from django.test import Client
        topic = Topic.objects.create(title='Thử qua Cloudflare', answers=[['Một']])
        client = Client(enforce_csrf_checks=True)
        headers = {'HTTP_HOST':'example.trycloudflare.com', 'HTTP_X_FORWARDED_PROTO':'https'}
        page = client.get('/', **headers)
        self.assertEqual(page.status_code, 200)
        token = client.cookies['csrftoken'].value
        payload = json.dumps({'name':'An', 'topics':[topic.id]})
        response = client.post('/api/rooms/', data=payload, content_type='application/json', HTTP_ORIGIN='https://example.trycloudflare.com', HTTP_X_CSRFTOKEN=token, **headers)
        self.assertEqual(response.status_code, 200)
        rejected = client.post('/api/rooms/', data=payload, content_type='application/json', HTTP_ORIGIN='https://other.example', HTTP_X_CSRFTOKEN=token, **headers)
        self.assertEqual(rejected.status_code, 403)

    def test_cloudflare_origin_connects_to_room_websocket(self):
        topic = Topic.objects.create(title='Thử WebSocket Cloudflare', answers=[['Một']])
        Room.objects.create(code='CLOUD2', settings={'topics':[topic.id]}, state={'phase':'waiting','host':'h','players':[{'token':'h','name':'An','lives':2}],'used':[],'topic_order':[],'topic_index':0,'turn':None,'deadline':None,'message':''})
        async_to_sync(self.connect_cloudflare)()

    async def connect_cloudflare(self):
        headers = [(b'host', b'example.trycloudflare.com'), (b'origin', b'https://example.trycloudflare.com')]
        client = WebsocketCommunicator(application, '/ws/room/CLOUD2/', headers=headers)
        self.assertTrue((await client.connect())[0])
        await client.send_json_to({'type':'join','token':'h'})
        self.assertEqual((await client.receive_json_from())['type'], 'joined')
        await client.receive_json_from()
        await client.disconnect()

    def test_create_validates_payload_and_settings(self):
        from django.test import Client
        import json
        client = Client()
        topic = Topic.objects.create(title='Thử', answers=[['Một']])
        for payload in ([], {'topics': '1'}, {'name':'A', 'topics':[topic.id], 'seconds': 999}):
            response = client.post('/api/rooms/', data=json.dumps(payload), content_type='application/json')
            self.assertEqual(response.status_code, 400)
        response = client.post('/api/rooms/', data=json.dumps({'name':'A', 'topics':[topic.id], 'strict_accents':True}), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Room.objects.get(code=response.json()['code']).settings['strict_accents'])

class RaceTests(TransactionTestCase):
    def test_first_to_shore_wins_with_other_player_alive(self):
        topic = Topic.objects.create(title='Màu', answers=[['Đỏ'], ['Cam'], ['Vàng'], ['Tím']])
        Room.objects.create(code='RACE23', settings={'seconds': 60, 'lives': 3, 'target': 2, 'hint_chance': 0, 'strict_accents': False, 'topics': [topic.id]}, state={'phase':'waiting', 'host':'host-token', 'players':[{'token':'host-token','name':'A','lives':3,'progress':0}], 'used':[], 'topic_order':[], 'topic_index':0, 'turn':None, 'deadline':None, 'message':''})
        async_to_sync(self.play_race)()

    async def play_race(self):
        header = [(b'origin', b'http://localhost')]
        a = WebsocketCommunicator(application, '/ws/room/RACE23/', headers=header)
        b = WebsocketCommunicator(application, '/ws/room/RACE23/', headers=header)
        self.assertTrue((await a.connect())[0]); self.assertTrue((await b.connect())[0])
        await a.send_json_to({'type':'join', 'token':'host-token'})
        await a.receive_json_from(); await a.receive_json_from()
        await b.send_json_to({'type':'join', 'name':'B'})
        await b.receive_json_from(); await b.receive_json_from(); await a.receive_json_from()
        await a.send_json_to({'type':'start'})
        await a.receive_json_from(); await b.receive_json_from()
        await a.send_json_to({'type':'answer', 'text':'đỏ'})
        first = await a.receive_json_from(); await b.receive_json_from()
        self.assertEqual(first['state']['players'][0]['progress'], 1)
        await b.send_json_to({'type':'answer', 'text':'cam'})
        await a.receive_json_from(); await b.receive_json_from()
        await a.send_json_to({'type':'answer', 'text':'vàng'})
        won = await a.receive_json_from(); other = await b.receive_json_from()
        self.assertEqual(won['state']['phase'], 'finished')
        self.assertEqual(won['state']['winner'], won['you'])
        self.assertNotEqual(other['state']['winner'], other['you'])
        self.assertEqual(other['state']['players'][1]['lives'], 3)
        await a.disconnect(); await b.disconnect()

class RaceRulesTests(SimpleTestCase):
    def test_topic_changes_after_ten_correct_answers_not_a_player_round(self):
        from .consumers import next_turn
        state = {'phase':'playing', 'players':[{'token':'a', 'lives':2}, {'token':'b', 'lives':2}], 'topic_order':['1','2'], 'topic_index':0, 'used':[0], 'turns_taken':0, 'message':''}
        settings = {'seconds':20}
        topics = {'1':{'answers':[[str(i)] for i in range(12)]}, '2':{'answers':[['Ba']]}}
        next_turn(state, settings, topics, 'a')
        self.assertEqual(state['topic_index'], 0)
        state['used'].append(1)
        next_turn(state, settings, topics, 'b')
        self.assertEqual(state['topic_index'], 0)
        state['used'] = list(range(9))
        next_turn(state, settings, topics, 'a')
        self.assertEqual(state['topic_index'], 0)
        state['used'].append(9)
        next_turn(state, settings, topics, 'b')
        self.assertEqual(state['topic_index'], 1)
        self.assertEqual(state['used'], [])

    def test_exhausted_topic_only_changes_on_timeout_and_keeps_history(self):
        from .consumers import next_turn
        state = {'phase':'playing', 'players':[{'token':'a', 'lives':2}, {'token':'b', 'lives':2}], 'topic_order':['1','2'], 'topic_index':0, 'used':[0,1], 'message':''}
        topics = {'1':{'answers':[['Một'], ['Hai']]}, '2':{'answers':[['Ba']]}}
        next_turn(state, {'seconds':20}, topics, 'a')
        self.assertEqual(state['topic_index'], 0)
        next_turn(state, {'seconds':20}, topics, 'b', timed_out=True)
        self.assertEqual(state['topic_index'], 1)
        self.assertEqual(state['used'], [])
        next_turn(state, {'seconds':20}, topics, 'a', timed_out=True)
        self.assertEqual(state['topic_index'], 0)
        self.assertEqual(state['used'], [0, 1])
        self.assertEqual(state['topic_answer_count'], 0)

    def test_single_topic_keeps_used_answers_across_rounds(self):
        from .consumers import next_turn
        state = {'phase':'playing', 'players':[{'token':'a', 'lives':2}, {'token':'b', 'lives':2}], 'topic_order':['1'], 'topic_index':0, 'used':[0], 'turns_taken':0, 'message':''}
        topics = {'1':{'answers':[['Một'], ['Hai']]}}
        next_turn(state, {'seconds':20}, topics, 'a')
        next_turn(state, {'seconds':20}, topics, 'b')
        self.assertEqual(state['used'], [0])

    def test_sample_topics_have_multiple_nonempty_answers(self):
        from .management.commands.seed_topics import TOPICS
        self.assertGreaterEqual(len(TOPICS), 17)
        for title, answers in TOPICS.items():
            self.assertGreaterEqual(len(answers), 3, title)
            self.assertTrue(all(a.strip() for a in answers), title)

class TimeoutRetreatTests(TransactionTestCase):
    def test_timeout_retreats_and_costs_one_life(self):
        topic = Topic.objects.create(title='Test', answers=[['Một'], ['Hai'], ['Ba']])
        Room.objects.create(code='TIME23', settings={'seconds':1, 'lives':2, 'target':3, 'hint_chance':0, 'strict_accents':False, 'topics':[topic.id]}, state={'phase':'waiting', 'host':'h', 'players':[{'token':'h','name':'A','lives':2,'progress':0}], 'used':[], 'topic_order':[], 'topic_index':0, 'turn':None, 'deadline':None, 'message':''})
        async_to_sync(self.exercise_timeout)()

    async def exercise_timeout(self):
        headers = [(b'origin', b'http://localhost')]
        a = WebsocketCommunicator(application, '/ws/room/TIME23/', headers=headers)
        b = WebsocketCommunicator(application, '/ws/room/TIME23/', headers=headers)
        self.assertTrue((await a.connect())[0]); self.assertTrue((await b.connect())[0])
        await a.send_json_to({'type':'join', 'token':'h'}); await a.receive_json_from(); await a.receive_json_from()
        await b.send_json_to({'type':'join', 'name':'B'}); await b.receive_json_from(); await b.receive_json_from(); await a.receive_json_from()
        await a.send_json_to({'type':'start'}); await a.receive_json_from(); await b.receive_json_from()
        await a.send_json_to({'type':'answer', 'text':'một'}); await a.receive_json_from(); await b.receive_json_from()
        await b.send_json_to({'type':'answer', 'text':'hai'}); await a.receive_json_from(); await b.receive_json_from()
        timeout = await a.receive_json_from(timeout=3); await b.receive_json_from(timeout=3)
        self.assertEqual(timeout['state']['players'][0]['progress'], 0)
        self.assertEqual(timeout['state']['players'][0]['lives'], 1)
        self.assertEqual(timeout['state']['event']['kind'], 'timeout')
        await a.disconnect(); await b.disconnect()

class EndlessModeTests(TransactionTestCase):
    def test_endless_does_not_end_at_evolution_target(self):
        topic = Topic.objects.create(title='Số', answers=[['Một'], ['Hai'], ['Ba'], ['Bốn']])
        Room.objects.create(code='ENDL23', settings={'seconds': 30, 'lives': 2, 'target': 2, 'mode':'endless', 'hint_chance':0, 'strict_accents':False, 'topics':[topic.id]}, state={'phase':'waiting', 'host':'host', 'players':[{'token':'host','name':'A','lives':2,'progress':0}], 'used':[], 'topic_order':[], 'topic_index':0, 'turn':None, 'deadline':None, 'message':''})
        async_to_sync(self.play_endless)()

    async def play_endless(self):
        header = [(b'origin', b'http://localhost')]
        a = WebsocketCommunicator(application, '/ws/room/ENDL23/', headers=header)
        b = WebsocketCommunicator(application, '/ws/room/ENDL23/', headers=header)
        self.assertTrue((await a.connect())[0]); self.assertTrue((await b.connect())[0])
        await a.send_json_to({'type':'join','token':'host'}); await a.receive_json_from(); await a.receive_json_from()
        await b.send_json_to({'type':'join','name':'B'}); await b.receive_json_from(); await b.receive_json_from(); await a.receive_json_from()
        await a.send_json_to({'type':'start'}); await a.receive_json_from(); await b.receive_json_from()
        for player, answer in ((a, 'một'), (b, 'hai'), (a, 'ba')):
            await player.send_json_to({'type':'answer','text':answer})
            state_a = await a.receive_json_from(); await b.receive_json_from()
        self.assertEqual(state_a['state']['players'][0]['progress'], 2)
        self.assertEqual(state_a['state']['phase'], 'playing')
        self.assertEqual(state_a['settings']['mode'], 'endless')
        await a.disconnect(); await b.disconnect()

    def test_create_room_mode_validation(self):
        import json
        from django.test import Client
        topic = Topic.objects.create(title='Thử', answers=[['Một']])
        client = Client()
        data = {'name':'A','topics':[topic.id], 'mode':'endless'}
        result = client.post('/api/rooms/', data=json.dumps(data), content_type='application/json')
        self.assertEqual(result.status_code, 200)
        self.assertEqual(Room.objects.get(code=result.json()['code']).settings['mode'], 'endless')
        data['mode'] = 'unknown'
        self.assertEqual(client.post('/api/rooms/', data=json.dumps(data), content_type='application/json').status_code, 400)

class AnswerBankTests(TransactionTestCase):
    def test_new_topics_and_regional_aliases(self):
        from django.core.management import call_command
        from .management.commands.new_topics import NEW_TOPICS
        call_command('seed_topics', verbosity=0)
        for title, entries in NEW_TOPICS.items():
            answers = Topic.objects.get(title=title).answers
            self.assertGreaterEqual(len(answers), 10, title)
            for entry in entries:
                names = entry.split('|')
                canonical = match_answer(names[0], answers, True)
                self.assertIsNotNone(canonical, (title, names[0]))
                for alias in names:
                    self.assertEqual(canonical, match_answer(alias, answers, True), (title, alias))
        celestial = Topic.objects.get(title='Kể tên một thiên thể trong Hệ Mặt Trời').answers
        self.assertEqual(match_answer('mặt trời', celestial, True), match_answer('thái dương', celestial, True))
        planets = Topic.objects.get(title='Kể tên một hành tinh trong Hệ Mặt Trời').answers
        self.assertIsNone(match_answer('mặt trời', planets, True))

    def test_additional_regional_answers(self):
        from django.core.management import call_command
        from .management.commands.local_answers import ADDITIONS, ALIASES
        call_command('seed_topics', verbosity=0)
        for title, entries in ADDITIONS.items():
            answers = Topic.objects.get(title=title).answers
            for entry in entries:
                names = entry.split('|')
                primary = match_answer(names[0], answers, True)
                self.assertIsNotNone(primary, (title, names[0]))
                for name in names:
                    self.assertEqual(primary, match_answer(name, answers, True), (title, name))
        for title, entries in ALIASES.items():
            answers = Topic.objects.get(title=title).answers
            for name, aliases in entries.items():
                primary = match_answer(name, answers, True)
                self.assertIsNotNone(primary, (title, name))
                for alias in aliases:
                    self.assertEqual(primary, match_answer(alias, answers, True), (title, alias))
        veg = Topic.objects.get(title='Kể tên một loại rau hoặc củ').answers
        self.assertEqual(match_answer('rau rút', veg, True), match_answer('rau nhút', veg, True))
        dishes = Topic.objects.get(title='Kể tên một món ăn Việt Nam').answers
        self.assertEqual(match_answer('đậu khuôn', dishes, True), match_answer('đậu hũ', dishes, True))
        aquatic = Topic.objects.get(title='Kể tên một con vật sống dưới nước').answers
        self.assertEqual(match_answer('cá thác lác', aquatic, True), match_answer('cá thát lát', aquatic, True))
        self.assertEqual(match_answer('cá ông tiên', aquatic, True), match_answer('cá cảnh ông tiên', aquatic, True))
        self.assertEqual(match_answer('cá trèn lá', aquatic, True), match_answer('cá trèn thủy tinh', aquatic, True))
        fruit = Topic.objects.get(title='Kể tên một loại trái cây').answers
        self.assertIsNotNone(match_answer('trái bình bát', fruit, True))
        self.assertNotEqual(match_answer('trái bình bát', fruit, True), match_answer('trái quách', fruit, True))
        cakes = Topic.objects.get(title='Kể tên một loại bánh').answers
        self.assertEqual(match_answer('bánh gio', cakes, True), match_answer('bánh ú tro', cakes, True))
        self.assertNotEqual(match_answer('tào phớ', dishes, True), match_answer('đậu hũ', dishes, True))

    def test_regional_and_bird_research_against_seeded_bank(self):
        from django.core.management import call_command
        from .management.commands.regional_answers import ALIASES, ADDITIONS, BIRDS
        call_command('seed_topics', verbosity=0)
        topics = {topic.title: topic.answers for topic in Topic.objects.all()}
        for title, entries in ALIASES.items():
            answers = topics[title]
            for name, aliases in entries.items():
                canonical = match_answer(name, answers, True)
                self.assertIsNotNone(canonical, (title, name))
                for alias in aliases:
                    self.assertEqual(canonical, match_answer(alias, answers, True), (title, name, alias))
        for title, items in ADDITIONS.items():
            answers = topics[title]
            for item in items:
                names = item.split('|')
                canonical = match_answer(names[0], answers, True)
                self.assertIsNotNone(canonical, (title, names[0]))
                for alias in names:
                    self.assertEqual(canonical, match_answer(alias, answers, True), (title, alias))
        birds = topics[BIRDS]
        for bird in ['tu hú', 'chèo bẻo', 'chào mào', 'cà cưỡng', 'vành khuyên', 'rẽ giun', 'te vàng', 'cò', 'gà', 'vịt xiêm']:
            self.assertIsNotNone(match_answer(bird, birds, True), bird)
        self.assertEqual(match_answer('con chim chèo bẻo', birds, True), match_answer('chèo bẻo', birds, True))
        self.assertEqual(match_answer('ngan', birds, True), match_answer('vịt xiêm', birds, True))
        self.assertEqual(match_answer('chim cắt lớn', birds, True), match_answer('chim ưng peregrine', birds, True))
        animals = topics['Kể tên một con vật thường gặp']
        self.assertEqual(match_answer('con heo', animals, True), match_answer('lợn', animals, True))
        self.assertEqual(match_answer('con cá quả', animals, True), match_answer('cá lóc', animals, True))
        fruit = topics['Kể tên một loại trái cây']
        self.assertNotEqual(match_answer('roi', fruit, True), match_answer('mận Bắc', fruit, True))
        self.assertEqual(match_answer('roi', fruit, True), match_answer('mận miền Nam', fruit, True))
        self.assertIsNone(match_answer('dua', fruit, False))
        vegetables = topics['Kể tên một loại rau hoặc củ']
        self.assertEqual(match_answer('mã thầy', vegetables, True), match_answer('củ năng', vegetables, True))
        self.assertNotEqual(match_answer('củ sắn', vegetables, True), match_answer('khoai mì', vegetables, True))

    def test_audited_aliases_and_equivalent_existing_rows(self):
        from django.core.management import call_command
        from .management.commands.audited_answers import ALIASES
        from .answer_equivalences import answer_canonical_indices
        call_command('seed_topics', verbosity=0)
        topics = {topic.title: topic.answers for topic in Topic.objects.all()}
        for title, entries in ALIASES.items():
            names = {row[0] for row in topics[title]}
            self.assertFalse(set(entries) - names, title)
            for name, aliases in entries.items():
                expected = match_answer(name, topics[title], True)
                self.assertIsNotNone(expected, (title, name))
                for alias in aliases:
                    self.assertEqual(match_answer(alias, topics[title], True), expected, (title, alias))
        for title, first, second in [
            ('Kể tên một nhạc cụ', 'Đàn kèn melodica', 'Kèn melodica'),
            ('Kể tên một vật dụng trong phòng ngủ', 'Vỏ gối', 'Áo gối'),
            ('Kể tên một loại rau hoặc củ', 'Húng chanh', 'Lá húng chanh'),
            ('Kể tên một loại đồ uống', 'Nước cam', 'Nước cam ép'),
        ]:
            answers = topics[title]
            primary = match_answer(first, answers, True)
            self.assertIsNotNone(primary)
            self.assertEqual(primary, match_answer(second, answers, True))
            old_index = next(i for i, row in enumerate(answers) if row[0] == second)
            self.assertEqual(answer_canonical_indices(answers)[old_index], primary)
            self.assertNotEqual(find_hint(second + 'z', answers, [old_index], True), first)
        animals = topics['Kể tên một con vật thường gặp']
        self.assertEqual(match_answer('con chó', animals, True), match_answer('chó', animals, True))
        self.assertIsNone(match_answer('con cho', animals, True))
        self.assertEqual(match_answer('con cho', animals, False), match_answer('chó', animals, False))
        self.assertIsNone(match_answer('Sao Diêm Vương', topics['Kể tên một hành tinh trong Hệ Mặt Trời'], False))

    def test_common_aquatic_and_city_answers(self):
        from django.core.management import call_command
        call_command('seed_topics', verbosity=0)
        water = Topic.objects.get(title='Kể tên một con vật sống dưới nước').answers
        cities = Topic.objects.get(title='Kể tên một tỉnh hoặc thành phố của Việt Nam').answers
        for strict in (True, False):
            fish = match_answer('cá', water, strict)
            self.assertIsNotNone(fish)
            self.assertEqual(fish, match_answer('con cá', water, strict))
            self.assertIsNotNone(match_answer('cá chép', water, strict))
            self.assertNotEqual(fish, match_answer('cá chép', water, strict))
            self.assertEqual(match_answer('sứa', water, strict), match_answer('con sứa', water, strict))
            self.assertIsNotNone(match_answer('san hô', water, strict))
            vinh = match_answer('Vinh', cities, strict)
            self.assertIsNotNone(vinh)
            self.assertEqual(vinh, match_answer('Thành phố Vinh', cities, strict))
            self.assertEqual(vinh, match_answer('TP. Vinh', cities, strict))
            self.assertNotEqual(vinh, match_answer('Nghệ An', cities, strict))
            self.assertIsNotNone(match_answer('Nha Trang', cities, strict))
        self.assertEqual(match_answer('ca', water, False), match_answer('cá', water, False))
        self.assertIsNone(match_answer('ca', water, True))
        self.assertEqual(match_answer('Da Lat', cities, False), match_answer('Đà Lạt', cities, False))
        self.assertIsNone(match_answer('Da Lat', cities, True))

    def test_expanded_bank_has_unique_exact_aliases_and_seed_is_repeatable(self):
        from collections import defaultdict
        from django.core.management import call_command
        call_command('seed_topics', verbosity=0)
        snapshot = {t.title: t.answers for t in Topic.objects.all()}
        self.assertGreaterEqual(sum(len(answers) for answers in snapshot.values()), 1200)
        for title, answers in snapshot.items():
            lookup = defaultdict(set)
            for index, aliases in enumerate(answers):
                for alias in aliases:
                    lookup[normalize(alias, True)].add(index)
            conflicts = [key for key, indexes in lookup.items() if len(indexes) > 1]
            self.assertEqual(conflicts, [], title)
        call_command('seed_topics', verbosity=0)
        self.assertEqual(snapshot, {t.title: t.answers for t in Topic.objects.all()})
        fruit = snapshot['Kể tên một loại trái cây']
        self.assertEqual(match_answer('na', fruit, False), match_answer('mãng cầu', fruit, False))
        self.assertEqual(match_answer('phúc bồn tử', fruit, False), match_answer('mâm xôi', fruit, False))
        self.assertIsNone(match_answer('dua', fruit, False))
        self.assertEqual(match_answer('quả măng cụt', fruit, False), match_answer('măng cụt', fruit, False))
        drinks = snapshot['Kể tên một loại đồ uống']
        self.assertEqual(match_answer('nước ép mía', drinks, False), match_answer('nước mía', drinks, False))
        self.assertEqual(match_answer('trà hoa nhài', drinks, False), match_answer('trà lài', drinks, False))
        flowers = snapshot['Kể tên một loài hoa']
        self.assertEqual(match_answer('hoa cánh bướm', flowers, False), match_answer('hoa sao nhái', flowers, False))

class QuickEmoteTests(TransactionTestCase):
    def test_presets_are_broadcast_and_rate_limited(self):
        topic = Topic.objects.create(title='Thử', answers=[['Một'], ['Hai']])
        Room.objects.create(code='EMOT23', settings={'seconds':30,'lives':2,'hint_chance':0,'topics':[topic.id]}, state={'phase':'waiting','host':'h','players':[{'token':'h','name':'An','lives':2,'progress':0}],'used':[],'topic_order':[],'topic_index':0,'turn':None,'deadline':None,'message':''})
        async_to_sync(self.exercise_emotes)()

    async def exercise_emotes(self):
        headers = [(b'origin', b'http://localhost')]
        a = WebsocketCommunicator(application, '/ws/room/EMOT23/', headers=headers)
        b = WebsocketCommunicator(application, '/ws/room/EMOT23/', headers=headers)
        self.assertTrue((await a.connect())[0]); self.assertTrue((await b.connect())[0])
        await a.send_json_to({'type':'join','token':'h'}); await a.receive_json_from(); await a.receive_json_from()
        await b.send_json_to({'type':'join','name':'Bình'}); await b.receive_json_from(); await b.receive_json_from(); await a.receive_json_from()
        await a.send_json_to({'type':'emote', 'code':'praise', 'text':'không được gửi'})
        sent = await a.receive_json_from(); received = await b.receive_json_from()
        self.assertEqual(sent, received)
        self.assertEqual(sent['type'], 'emote')
        self.assertEqual(sent['text'], 'Hay lắm!')
        self.assertEqual(sent['name'], 'An')
        self.assertNotIn('h', sent['actor'])
        await a.send_json_to({'type':'emote', 'code':'tease'})
        self.assertTrue(await b.receive_nothing(timeout=.15))
        await b.send_json_to({'type':'emote', 'code':'<script>'})
        self.assertTrue(await a.receive_nothing(timeout=.15))
        await b.send_json_to({'type':'emote', 'code':'celebrate'})
        celebr_a = await a.receive_json_from(); celebr_b = await b.receive_json_from()
        self.assertEqual(celebr_a, celebr_b)
        self.assertEqual((celebr_a['emoji'], celebr_a['text']), ('🎉', 'Tuyệt vời!'))
        await a.disconnect(); await b.disconnect()


class EmoteCatalogTests(TransactionTestCase):
    def test_all_ui_emotes_have_a_server_preset(self):
        from django.test import Client
        from game.consumers import EMOTES
        import re
        Topic.objects.create(title='Thử', answers=[['Một']])
        Room.objects.create(code='UIEM23', settings={'topics': []}, state={})
        html = Client().get('/room/UIEM23/').content.decode()
        self.assertEqual(set(re.findall(r'data-emote="([a-z]+)"', html)), set(EMOTES))
        self.assertGreaterEqual(len(EMOTES), 12)

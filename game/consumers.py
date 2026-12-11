import asyncio
import hashlib
import random
import re
import time
import unicodedata
import uuid
from difflib import SequenceMatcher
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from .models import Room, Topic
from .answer_equivalences import answer_canonical_indices

locks = {}
timers = {}
ANSWERS_PER_TOPIC = 10

# Only these short, friendly presets can be sent; arbitrary player text is not broadcast.
EMOTES = {
    'praise': ('👏', 'Hay lắm!'),
    'cheer': ('💪', 'Cố lên!'),
    'amazed': ('🤩', 'Đỉnh quá!'),
    'tease': ('😏', 'Bắt kịp tôi nào!'),
    'hurry': ('⏰', 'Nhanh lên nào!'),
    'laugh': ('😆', 'Vui quá!'),
    'thanks': ('💛', 'Cảm ơn nhé!'),
    'gg': ('🤝', 'Chơi đẹp lắm!'),
    'ready': ('🚀', 'Sẵn sàng rồi!'),
    'think': ('🤔', 'Để tôi nghĩ...'),
    'oops': ('😅', 'Ôi suýt nữa!'),
    'celebrate': ('🎉', 'Tuyệt vời!'),
}

def normalize(value, strict=False):
    value = unicodedata.normalize('NFC', value.casefold().strip())
    if not strict:
        value = ''.join(c for c in unicodedata.normalize('NFD', value) if unicodedata.category(c) != 'Mn').replace('đ', 'd')
    return ' '.join(re.sub(r'[^\w\s]', '', value).split())

def public_id(token):
    return hashlib.sha256(token.encode()).hexdigest()[:16] if token else None

def match_answer(text, answers, strict):
    key = normalize(text, True)
    if not key:
        return None
    canonical = answer_canonical_indices(answers)
    exact = {canonical[i] for i, aliases in enumerate(answers) if any(normalize(alias, True) == key for alias in aliases)}
    if len(exact) == 1:
        return next(iter(exact))
    if strict or len(exact) > 1:
        return None
    loose_key = normalize(text, False)
    loose = {canonical[i] for i, aliases in enumerate(answers) if any(normalize(alias, False) == loose_key for alias in aliases)}
    return next(iter(loose)) if len(loose) == 1 else None

def find_hint(text, answers, used, strict):
    key = normalize(text, strict)
    if len(key) < 3:
        return None
    canonical = answer_canonical_indices(answers)
    used_groups = {canonical[i] for i in used if 0 <= i < len(canonical)}
    choices_by_group = {}
    for i, aliases in enumerate(answers):
        group = canonical[i]
        if group in used_groups:
            continue
        score = max(SequenceMatcher(None, key, normalize(alias, strict)).ratio() for alias in aliases)
        if score >= .72 and key != normalize(aliases[0], strict):
            choices_by_group[group] = max(score, choices_by_group.get(group, 0))
    choices = [(score, answers[index][0]) for index, score in choices_by_group.items()]
    choices.sort(reverse=True)
    return choices[0][1] if choices and (len(choices) == 1 or choices[0][0] - choices[1][0] >= .05) else None

@database_sync_to_async
def load_room(code):
    try:
        room = Room.objects.get(code=code)
    except Room.DoesNotExist:
        return None
    topics = {str(t.id): {'title': t.title, 'answers': t.answers} for t in Topic.objects.filter(id__in=room.settings['topics'])}
    return room.settings, room.state, topics

@database_sync_to_async
def save_room(code, state):
    Room.objects.filter(code=code).update(state=state)

def topic_for(state, topics):
    order = state.get('topic_order', [])
    return topics.get(str(order[state['topic_index']])) if order and state['topic_index'] < len(order) else None

def change_topic(state):
    current = str(state['topic_order'][state['topic_index']])
    history = state.setdefault('used_by_topic', {})
    history[current] = list(state['used'])
    state['topic_index'] = (state['topic_index'] + 1) % len(state['topic_order'])
    next_topic = str(state['topic_order'][state['topic_index']])
    state['used'] = list(history.get(next_topic, []))
    state['topic_answer_count'] = 0

def next_turn(state, settings, topics, current, timed_out=False):
    players = state['players']
    alive = [p for p in players if p['lives'] > 0]
    if len(alive) <= 1:
        state.update(phase='finished', winner=alive[0]['token'] if alive else None, turn=None, deadline=None, message=(f"{alive[0]['name']} chiến thắng!" if alive else 'Ván chơi kết thúc.'))
        return
    idx = next((i for i, p in enumerate(players) if p['token'] == current), -1)
    for offset in range(1, len(players) + 1):
        candidate = players[(idx + offset) % len(players)]
        if candidate['lives'] > 0:
            state['turn'] = candidate['token']
            state['deadline'] = time.time() + settings['seconds']
            break
    state['turns_taken'] = state.get('turns_taken', 0) + 1
    reached_limit = state.get('topic_answer_count', len(state['used'])) >= ANSWERS_PER_TOPIC
    if topic_for(state, topics) and (timed_out or reached_limit):
        change_topic(state)
        if len(state['topic_order']) > 1:
            state['message'] += ' Đã chuyển chủ đề mới.'

class RoomConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.code = self.scope['url_route']['kwargs']['code'].upper()
        self.group = 'room_' + self.code
        self.token = None
        self.last_emote_at = 0.0
        if not re.fullmatch(r'[A-Z2-9]{6}', self.code) or not await load_room(self.code):
            await self.close(code=4404)
            return
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group, self.channel_name)
        # Player identity and turn remain intact during temporary disconnects.

    async def broadcast(self):
        await self.channel_layer.group_send(self.group, {'type': 'room_update'})

    async def room_emote(self, event):
        if self.token:
            await self.send_json({'type': 'emote', 'actor': event['actor'], 'name': event['name'], 'code': event['code'], 'emoji': event['emoji'], 'text': event['text']})

    async def room_update(self, event):
        if not self.token:
            return
        loaded = await load_room(self.code)
        if not loaded:
            return
        settings, state, topics = loaded
        topic = topic_for(state, topics)
        public = {k: v for k, v in state.items() if k not in ('host', 'topic_order', 'used', 'used_by_topic', 'players')}
        public['players'] = [{'id': public_id(p['token']), 'name': p['name'], 'lives': p['lives'], 'progress': p.get('progress', 0)} for p in state['players']]
        public['turn'] = public_id(state.get('turn'))
        public['winner'] = public_id(state.get('winner'))
        public['topic'] = topic['title'] if topic else None
        public['used_answers'] = [topic['answers'][i][0] for i in state['used'] if topic and i < len(topic['answers'])]
        public['topic_answer_count'] = state.get('topic_answer_count', len(state['used']))
        await self.send_json({'type': 'state', 'state': public, 'settings': settings, 'you': public_id(self.token), 'is_host': state['host'] == self.token, 'server_time': time.time()})

    async def receive_json(self, content):
        if not isinstance(content, dict):
            return
        action = content.get('type')
        async with locks.setdefault(self.code, asyncio.Lock()):
            loaded = await load_room(self.code)
            if not loaded:
                return
            settings, state, topics = loaded
            if action == 'join':
                token = str(content.get('token', ''))
                player = next((p for p in state['players'] if p['token'] == token), None)
                if not player:
                    name = str(content.get('name', '')).strip()[:24]
                    if state['phase'] != 'waiting' or not name or len(state['players']) >= 16:
                        await self.send_json({'type': 'error', 'message': 'Không thể vào phòng: ván đã bắt đầu, phòng đã đầy hoặc tên trống.'})
                        return
                    if any(p['name'].casefold() == name.casefold() for p in state['players']):
                        await self.send_json({'type': 'error', 'message': 'Tên này đã có trong phòng. Hãy chọn tên khác.'})
                        return
                    token = uuid.uuid4().hex
                    player = {'token': token, 'name': name, 'lives': settings['lives'], 'progress': 0, 'online': False}
                    state['players'].append(player)
                self.token = token
                await save_room(self.code, state)
                await self.send_json({'type': 'joined', 'token': token})
                await self.broadcast()
                self.schedule(state)
                return
            player = next((p for p in state['players'] if p['token'] == self.token), None)
            if not player:
                return
            if action == 'emote':
                code = content.get('code')
                if not isinstance(code, str) or code not in EMOTES:
                    return
                now = time.monotonic()
                if now - self.last_emote_at < 2:
                    return
                self.last_emote_at = now
                emoji, text = EMOTES[code]
                await self.channel_layer.group_send(self.group, {'type': 'room_emote', 'actor': public_id(self.token), 'name': player['name'], 'code': code, 'emoji': emoji, 'text': text})
                return
            if action == 'start' and self.token == state['host'] and state['phase'] in ('waiting', 'finished'):
                if len(state['players']) < 2:
                    await self.send_json({'type': 'error', 'message': 'Cần ít nhất 2 người để bắt đầu.'})
                    return
                if not topics:
                    await self.send_json({'type': 'error', 'message': 'Không tìm thấy chủ đề.'})
                    return
                for p in state['players']:
                    p['lives'] = settings['lives']
                    p['progress'] = 0
                order = list(topics.keys())
                random.shuffle(order)
                state.pop('event', None)
                state.update(phase='playing', winner=None, turns_taken=0, topic_order=order, topic_index=0, used=[], used_by_topic={}, topic_answer_count=0, turn=state['players'][0]['token'], deadline=time.time() + settings['seconds'], message='Ván chơi bắt đầu!')
            elif action in ('answer', 'hint') and state['phase'] == 'playing' and state['turn'] == self.token:
                if time.time() >= state['deadline']:
                    await self.expire_locked(state, settings, topics)
                    return
                text = str(content.get('text', '')).strip()[:100]
                topic = topic_for(state, topics)
                if not topic:
                    return
                if action == 'hint':
                    hint = find_hint(text, topic['answers'], state['used'], settings['strict_accents']) if random.randrange(100) < settings['hint_chance'] else None
                    await self.send_json({'type': 'hint', 'value': hint, 'text': text})
                    return
                index = match_answer(text, topic['answers'], settings['strict_accents'])
                if index is None:
                    await self.send_json({'type': 'answer_error', 'message': 'Chưa nhận ra đáp án. Hãy thử lại; nếu tên dễ nhầm, hãy nhập đủ dấu.'})
                    return
                canonical = answer_canonical_indices(topic['answers'])
                if index in {canonical[i] for i in state['used'] if 0 <= i < len(canonical)}:
                    await self.send_json({'type': 'answer_error', 'message': 'Đáp án này đã được dùng rồi.'})
                    return
                state['topic_answer_count'] = state.get('topic_answer_count', len(state['used'])) + 1
                state['used'].append(index)
                topic_id = str(state['topic_order'][state['topic_index']])
                state.setdefault('used_by_topic', {})[topic_id] = list(state['used'])
                player['progress'] = player.get('progress', 0) + 1
                state['message'] = f"{player['name']} trả lời đúng: {topic['answers'][index][0]}"
                state['event'] = {'id': uuid.uuid4().hex, 'kind': 'correct', 'actor': public_id(player['token']), 'player': player['name'], 'answer': topic['answers'][index][0]}
                if settings.get('mode', 'evolution') == 'evolution' and player['progress'] >= settings.get('target', 6):
                    state.update(phase='finished', winner=self.token, turn=None, deadline=None, message=f"{player['name']} đã lên bờ và chiến thắng!")
                else:
                    next_turn(state, settings, topics, self.token)
            else:
                return
            await save_room(self.code, state)
            await self.broadcast()
            self.schedule(state)

    def schedule(self, state):
        old = timers.pop(self.code, None)
        if old and old is not asyncio.current_task():
            old.cancel()
        if state['phase'] == 'playing' and state['deadline']:
            timers[self.code] = asyncio.create_task(self.wait_for_deadline(state['deadline']))

    async def wait_for_deadline(self, deadline):
        await asyncio.sleep(max(0, deadline - time.time()))
        async with locks.setdefault(self.code, asyncio.Lock()):
            loaded = await load_room(self.code)
            if loaded:
                settings, state, topics = loaded
                if state['phase'] == 'playing' and state['deadline'] == deadline and time.time() >= deadline:
                    await self.expire_locked(state, settings, topics)

    async def expire_locked(self, state, settings, topics):
        player = next((p for p in state['players'] if p['token'] == state['turn']), None)
        if not player:
            return
        player['lives'] -= 1
        player['progress'] = max(0, player.get('progress', 0) - 1)
        state['event'] = {'id': uuid.uuid4().hex, 'kind': 'timeout', 'actor': public_id(player['token']), 'player': player['name']}
        state['message'] = f"{player['name']} hết giờ, mất 1 máu!" + (' Đã bị loại.' if player['lives'] == 0 else '')
        next_turn(state, settings, topics, player['token'], timed_out=True)
        await save_room(self.code, state)
        await self.broadcast()
        self.schedule(state)

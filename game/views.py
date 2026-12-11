import secrets
import string
from django.shortcuts import render, get_object_or_404
from .models import Room, Topic

def home(request):
    return render(request, 'game/index.html', {'topics': Topic.objects.all()})

def room(request, code):
    room = get_object_or_404(Room, code=code.upper())
    return render(request, 'game/room.html', {'room': room})

def new_code():
    while True:
        code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
        if not Room.objects.filter(code=code).exists():
            return code

import json
import uuid
from django.http import JsonResponse
from django.views.decorators.http import require_POST

@require_POST
def create_room(request):
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict) or not isinstance(data.get('topics'), list) or len(data['topics']) > 100:
            raise ValueError()
        name = str(data.get('name', '')).strip()[:24]
        seconds = int(data.get('seconds', 20))
        lives = int(data.get('lives', 3))
        hint_chance = int(data.get('hint_chance', 40))
        target = int(data.get('target', 6))
        mode = data.get('mode', 'evolution')
        topic_ids = [int(x) for x in data.get('topics', [])]
        valid_ids = list(Topic.objects.filter(id__in=topic_ids).values_list('id', flat=True))
        if not name or not 5 <= seconds <= 120 or not 1 <= lives <= 10 or not 0 <= hint_chance <= 100 or mode not in ('evolution', 'endless') or not 3 <= target <= 12 or not valid_ids:
            raise ValueError()
    except (ValueError, TypeError, UnicodeDecodeError):
        return JsonResponse({'error': 'Vui lòng kiểm tra tên và cài đặt phòng.'}, status=400)
    token = uuid.uuid4().hex
    settings = {'seconds': seconds, 'lives': lives, 'hint_chance': hint_chance, 'target': target, 'mode': mode, 'strict_accents': data.get('strict_accents') is True, 'topics': valid_ids}
    state = {'phase': 'waiting', 'host': token, 'players': [{'token': token, 'name': name, 'lives': lives, 'progress': 0, 'online': False}], 'used': [], 'topic_order': [], 'topic_index': 0, 'turn': None, 'deadline': None, 'message': 'Chờ mọi người tham gia.'}
    room = Room.objects.create(code=new_code(), settings=settings, state=state)
    return JsonResponse({'code': room.code, 'token': token, 'url': f'/room/{room.code}/'})

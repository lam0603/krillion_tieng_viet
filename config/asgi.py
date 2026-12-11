import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
from django.core.asgi import get_asgi_application
http_application = get_asgi_application()
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.urls import path
from game.consumers import RoomConsumer

application = ProtocolTypeRouter({'http': http_application, 'websocket': AllowedHostsOriginValidator(URLRouter([path('ws/room/<str:code>/', RoomConsumer.as_asgi())]))})

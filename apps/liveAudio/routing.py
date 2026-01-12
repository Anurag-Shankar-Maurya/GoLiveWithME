from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'^ws/live-audio/(?P<modes>[^/]+)/$', consumers.LiveAudioConsumer.as_asgi()),
]

from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/live-audio/(?P<mode>camera|screen|none)/$', consumers.LiveAudioConsumer.as_asgi()),
]

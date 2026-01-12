from django.urls import path
from . import views

app_name = 'liveAudio'

urlpatterns = [
    path('live-audio/<str:mode>/', views.live_audio_view, name='live_audio'),
]

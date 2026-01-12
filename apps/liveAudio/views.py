from django.shortcuts import render
from django.contrib.auth.decorators import login_required


@login_required
def live_audio_view(request, mode='camera'):
    """
    View for the live audio interface.
    """
    context = {
        'mode': mode,
        'websocket_url': f'ws://localhost:8000/ws/live-audio/{mode}/',
    }
    return render(request, 'liveAudio/live_audio.html', context)

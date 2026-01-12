from django.shortcuts import render
from django.contrib.auth.decorators import login_required


def home_view(request):
    """
    View for the home page.
    """
    return render(request, 'home.html')


@login_required
def live_audio_view(request):
    """
    View for the live audio interface.
    """
    return render(request, 'liveAudio/live_audio.html')

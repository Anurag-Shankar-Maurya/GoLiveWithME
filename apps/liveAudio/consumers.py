import asyncio
import base64
import io
import json
import math
import os
import struct
import traceback

import cv2
import pyaudio
import PIL.Image
import mss

from channels.generic.websocket import AsyncWebsocketConsumer
from google import genai
from google.genai import types

FORMAT = pyaudio.paInt16
CHANNELS = 1
SEND_SAMPLE_RATE = 16000
RECEIVE_SAMPLE_RATE = 24000
CHUNK_SIZE = 1024

# Barge-in detection thresholds
BARGE_IN_THRESHOLD_DB = -35.0  # dB threshold for barge-in detection (more sensitive)
BARGE_IN_MIN_DURATION = 2      # Minimum chunks above threshold to trigger barge-in (faster response)

MODEL = "models/gemini-2.5-flash-native-audio-preview-12-2025"

# Clients for different API versions
def get_client(api_version="v1beta"):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key or api_key == "your_actual_gemini_api_key_here":
        raise ValueError("GEMINI_API_KEY not set or is placeholder. Please set a valid API key in your .env file.")

    return genai.Client(
        http_options={"api_version": api_version},
        api_key=api_key,
    )

tools = [
    types.Tool(google_search=types.GoogleSearch()),
]

CONFIG = types.LiveConnectConfig(
    response_modalities=[
        "AUDIO",
    ],
    media_resolution="MEDIA_RESOLUTION_LOW",
    speech_config=types.SpeechConfig(
        voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Aoede")
        )
    ),
    realtime_input_config=types.RealtimeInputConfig(turn_coverage="TURN_INCLUDES_ALL_INPUT"),
    context_window_compression=types.ContextWindowCompressionConfig(
        trigger_tokens=25600,
        sliding_window=types.SlidingWindow(target_tokens=12800),
    ),
    tools=tools,
)

pya = pyaudio.PyAudio()


def calculate_rms(audio_data):
    """Calculate RMS (Root Mean Square) of audio data for volume detection"""
    # Convert bytes to 16-bit signed integers
    samples = struct.unpack('<' + 'h' * (len(audio_data) // 2), audio_data)

    # Calculate RMS
    sum_squares = sum(sample ** 2 for sample in samples)
    rms = math.sqrt(sum_squares / len(samples))

    # Convert to dB (reference level: max 16-bit value)
    if rms > 0:
        db = 20 * math.log10(rms / 32767.0)
    else:
        db = -96.0  # Very quiet

    return db


class LiveAudioConsumer(AsyncWebsocketConsumer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.modes = set(['audio'])  # Default to audio
        self.session = None
        self.audio_in_queue = None
        self.out_queue = None
        self.audio_stream = None
        self.is_connected_to_gemini = False
        self.tasks = {}  # Track running tasks
        self.is_system_speaking = False  # Track when system is outputting audio
        self.system_speech_end_time = None  # Track when system speech should end
        self.last_audio_received = None  # Track last time we received audio from Gemini
        self.barge_in_counter = 0  # Track consecutive chunks above barge-in threshold

    async def connect(self):
        # Check authentication
        if not self.scope['user'].is_authenticated:
            await self.close()
            return

        await self.accept()

    async def receive(self, text_data):
        import json
        data = json.loads(text_data)

        # Handle initial configuration and connection
        if data.get('type') == 'setup' and not self.is_connected_to_gemini:
            config_data = data.get('config', {})
            await self.connect_to_gemini(config_data)

        # Handle mode changes
        elif data.get('type') == 'change_modes':
            new_modes = set(data.get('modes', ['audio']))
            await self.change_modes(new_modes)

        # Handle text input if already connected
        elif self.is_connected_to_gemini and self.session:
            text = data.get('text', '')
            if text.lower() == "q":
                await self.close()
            else:
                try:
                    await self.session.send(input=text or ".", end_of_turn=True)
                except Exception as e:
                    await self.send(text_data=json.dumps({
                        "type": "error",
                        "message": f"Failed to send message: {str(e)}"
                    }))

    async def connect_to_gemini(self, custom_config):
        # Extract modes from config (default to audio only)
        self.modes = set(custom_config.get('modes', ['audio']))

        # Extract configuration values
        voice_name = custom_config.get('voice', 'Aoede')
        system_instructions = custom_config.get('system_instructions', '')

        # Session handle from frontend (for resumption)
        session_handle = custom_config.get('session_handle')

        # Model parameters
        temperature = float(custom_config.get('temperature', 1.0))
        top_p = float(custom_config.get('top_p', 0.95))
        
        # Response modality
        response_modality = custom_config.get('response_modality', 'AUDIO')
        
        # Media resolution
        media_res_map = {
            'low': types.MediaResolution.MEDIA_RESOLUTION_LOW,
            'medium': types.MediaResolution.MEDIA_RESOLUTION_MEDIUM,
            'high': types.MediaResolution.MEDIA_RESOLUTION_HIGH,
        }
        media_resolution = media_res_map.get(
            custom_config.get('media_resolution', 'low').lower(),
            types.MediaResolution.MEDIA_RESOLUTION_LOW
        )
        
        # Thinking configuration
        thinking_enabled = custom_config.get('thinking_enabled', True)
        thinking_budget = int(custom_config.get('thinking_budget', 8000)) if thinking_enabled else 0
        include_thoughts = custom_config.get('include_thoughts', False)
        
        # Native audio features (require v1alpha)
        affective_dialog = custom_config.get('affective_dialog', False)
        proactive_audio = custom_config.get('proactive_audio', False)
        
        # Transcription options
        input_transcription = custom_config.get('input_transcription', False)
        output_transcription = custom_config.get('output_transcription', False)
        
        # VAD configuration
        vad_enabled = custom_config.get('vad_enabled', True)
        start_sensitivity = custom_config.get('start_sensitivity', 'medium')
        end_sensitivity = custom_config.get('end_sensitivity', 'medium')
        silence_duration = int(custom_config.get('silence_duration', 500))
        
        # Turn coverage
        turn_coverage = custom_config.get('turn_coverage', 'all')
        turn_coverage_map = {
            'all': 'TURN_INCLUDES_ALL_INPUT',
            'none': 'TURN_INCLUDES_NO_INPUT',
        }
        
        # Determine API version - v1alpha required for affective_dialog or proactive_audio
        requires_alpha = affective_dialog or proactive_audio
        api_version = "v1alpha" if requires_alpha else "v1beta"
        self.client = get_client(api_version)
        
        # Build thinking config
        thinking_config = types.ThinkingConfig(
            thinking_budget=thinking_budget,
            include_thoughts=include_thoughts
        ) if thinking_enabled else types.ThinkingConfig(thinking_budget=0)
        
        # Build VAD config
        start_sens_map = {
            'low': types.StartSensitivity.START_SENSITIVITY_LOW,
            'medium': types.StartSensitivity.START_SENSITIVITY_UNSPECIFIED,
            'high': types.StartSensitivity.START_SENSITIVITY_HIGH,
        }
        end_sens_map = {
            'low': types.EndSensitivity.END_SENSITIVITY_LOW,
            'medium': types.EndSensitivity.END_SENSITIVITY_UNSPECIFIED,
            'high': types.EndSensitivity.END_SENSITIVITY_HIGH,
        }
        
        automatic_activity_detection = types.AutomaticActivityDetection(
            disabled=not vad_enabled,
            start_of_speech_sensitivity=start_sens_map.get(start_sensitivity, types.StartSensitivity.START_SENSITIVITY_UNSPECIFIED),
            end_of_speech_sensitivity=end_sens_map.get(end_sensitivity, types.EndSensitivity.END_SENSITIVITY_UNSPECIFIED),
            silence_duration_ms=silence_duration,
        )
        
        realtime_input_config = types.RealtimeInputConfig(
            turn_coverage=turn_coverage_map.get(turn_coverage, 'TURN_INCLUDES_ALL_INPUT'),
            automatic_activity_detection=automatic_activity_detection,
        )
        
        # Build main config
        config_kwargs = {
            'response_modalities': [response_modality],
            'speech_config': types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
                )
            ),
            'media_resolution': media_resolution,
            'thinking_config': thinking_config,
            'realtime_input_config': realtime_input_config,
            'tools': tools,
            'temperature': temperature,
            'top_p': top_p,
        }
        
        # Add optional configs
        if system_instructions:
            config_kwargs['system_instruction'] = system_instructions
        
        if input_transcription:
            config_kwargs['input_audio_transcription'] = types.AudioTranscriptionConfig()
        
        if output_transcription:
            config_kwargs['output_audio_transcription'] = types.AudioTranscriptionConfig()
        
        # v1alpha features
        if affective_dialog:
            config_kwargs['enable_affective_dialog'] = True
        
        if proactive_audio:
            config_kwargs['proactivity'] = types.ProactivityConfig(proactive_audio=True)
        
        dynamic_config = types.LiveConnectConfig(**config_kwargs)
        
        try:
            self.gemini_task = asyncio.create_task(self.run_gemini_session(dynamic_config, session_handle))
            self.is_connected_to_gemini = True
            await self.send(text_data=json.dumps({
                "type": "status",
                "message": f"Connected using API {api_version}",
                "features": {
                    "affective_dialog": affective_dialog,
                    "proactive_audio": proactive_audio,
                    "thinking": thinking_enabled,
                    "vad": vad_enabled,
                }
            }))
        except Exception as e:
            await self.send(text_data=json.dumps({"type": "error", "message": str(e)}))

    async def change_modes(self, new_modes):
        """Dynamically change active modes without restarting the session"""
        print(f"[{self.scope['user'].username}] Changing modes from {self.modes} to {new_modes}")

        # Calculate mode changes
        modes_to_add = new_modes - self.modes
        modes_to_remove = self.modes - new_modes

        # Stop tasks for removed modes
        for mode in modes_to_remove:
            if mode in self.tasks:
                print(f"[{self.scope['user'].username}] Stopping {mode} task")
                self.tasks[mode].cancel()
                try:
                    await self.tasks[mode]
                except asyncio.CancelledError:
                    pass
                del self.tasks[mode]

        # Start tasks for added modes
        for mode in modes_to_add:
            if mode == "audio" and "audio" not in self.tasks:
                print(f"[{self.scope['user'].username}] Starting audio task")
                self.tasks["audio"] = asyncio.create_task(self.listen_audio())
            elif mode == "camera" and "camera" not in self.tasks:
                print(f"[{self.scope['user'].username}] Starting camera task")
                self.tasks["camera"] = asyncio.create_task(self.get_frames())
            elif mode == "screen" and "screen" not in self.tasks:
                print(f"[{self.scope['user'].username}] Starting screen task")
                self.tasks["screen"] = asyncio.create_task(self.get_screen())

        self.modes = new_modes
        await self.send(text_data=json.dumps({
            "type": "modes_changed",
            "modes": list(self.modes)
        }))

    async def _run_session_tasks(self, session, tg):
        """Common session task setup for both new and resumed sessions"""
        self.session = session
        self.audio_in_queue = asyncio.Queue()
        self.out_queue = asyncio.Queue(maxsize=10)

        # Start core tasks
        tg.create_task(self.send_realtime())
        tg.create_task(self.receive_audio())
        tg.create_task(self.play_audio())
        tg.create_task(self.monitor_speech_end())

        # Start mode-specific tasks
        if "audio" in self.modes:
            self.tasks["audio"] = tg.create_task(self.listen_audio())
        if "camera" in self.modes:
            self.tasks["camera"] = tg.create_task(self.get_frames())
        if "screen" in self.modes:
            self.tasks["screen"] = tg.create_task(self.get_screen())

        # Keep the session alive
        while True:
            await asyncio.sleep(1)

    async def run_gemini_session(self, config, frontend_session_handle=None):
        try:
            # Get previous session handle from Django cache or frontend
            from django.core.cache import cache
            session_handle = frontend_session_handle or cache.get(f"session_handle_{self.scope['user'].id}")

            print(f"[{self.scope['user'].username}] Starting session with modes: {self.modes}")

            # Try session resumption first if handle exists
            if session_handle:
                print(f"[{self.scope['user'].username}] Attempting to resume session with handle: {session_handle}")
                config.session_resumption = types.SessionResumptionConfig(
                    handle=session_handle
                )

                try:
                    async with (
                        self.client.aio.live.connect(model=MODEL, config=config) as session,
                        asyncio.TaskGroup() as tg,
                    ):
                        await self._run_session_tasks(session, tg)
                except Exception as e:
                    error_msg = str(e).lower()
                    if "invalid session handle" in error_msg or "session" in error_msg and ("invalid" in error_msg or "not found" in error_msg):
                        print(f"[{self.scope['user'].username}] Session handle invalid, starting fresh session")
                        # Clear invalid handle from cache
                        cache.delete(f"session_handle_{self.scope['user'].id}")
                        # Start new session without resumption
                        config.session_resumption = None
                        async with (
                            self.client.aio.live.connect(model=MODEL, config=config) as session,
                            asyncio.TaskGroup() as tg,
                        ):
                            await self._run_session_tasks(session, tg)
                    else:
                        raise e
            else:
                print(f"[{self.scope['user'].username}] Starting new session (no previous handle found)")
                async with (
                    self.client.aio.live.connect(model=MODEL, config=config) as session,
                    asyncio.TaskGroup() as tg,
                ):
                    await self._run_session_tasks(session, tg)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            await self.send(text_data=json.dumps({"type": "error", "message": f"Gemini Session Error: {str(e)}"}))
            traceback.print_exc()

    async def disconnect(self, close_code):
        self.is_connected_to_gemini = False

        print(f"[{self.scope['user'].username}] Disconnecting with code: {close_code}")

        # Cancel all running tasks
        for task_name, task in self.tasks.items():
            if not task.done():
                print(f"[{self.scope['user'].username}] Cancelling {task_name} task")
                task.cancel()
                try:
                    await asyncio.wait_for(task, timeout=2.0)  # Wait up to 2 seconds
                except asyncio.TimeoutError:
                    print(f"[{self.scope['user'].username}] {task_name} task didn't cancel cleanly")
                except asyncio.CancelledError:
                    pass
        self.tasks.clear()

        # Cancel the Gemini task with timeout
        if hasattr(self, 'gemini_task') and not self.gemini_task.done():
            print(f"[{self.scope['user'].username}] Cancelling Gemini session task")
            self.gemini_task.cancel()
            try:
                await asyncio.wait_for(self.gemini_task, timeout=3.0)  # Wait up to 3 seconds
            except asyncio.TimeoutError:
                print(f"[{self.scope['user'].username}] Gemini task didn't cancel cleanly")
            except asyncio.CancelledError:
                pass

        # Clean up audio streams more safely
        if self.audio_stream:
            try:
                print(f"[{self.scope['user'].username}] Cleaning up audio stream")
                # Stop stream if active
                if hasattr(self.audio_stream, 'is_active') and self.audio_stream.is_active():
                    try:
                        self.audio_stream.stop_stream()
                    except Exception as e:
                        print(f"Error stopping audio stream: {e}")

                # Close stream
                if hasattr(self.audio_stream, 'close'):
                    try:
                        self.audio_stream.close()
                    except Exception as e:
                        print(f"Error closing audio stream: {e}")

            except Exception as e:
                print(f"Error during audio stream cleanup: {e}")
            finally:
                self.audio_stream = None

        # Clear queues safely
        if self.audio_in_queue:
            try:
                # Clear any remaining items
                while not self.audio_in_queue.empty():
                    self.audio_in_queue.get_nowait()
            except Exception as e:
                print(f"Error clearing audio_in_queue: {e}")
            finally:
                self.audio_in_queue = None

        if self.out_queue:
            try:
                # Clear any remaining items
                while not self.out_queue.empty():
                    self.out_queue.get_nowait()
            except Exception as e:
                print(f"Error clearing out_queue: {e}")
            finally:
                self.out_queue = None

        # Clear session reference
        self.session = None

        print(f"[{self.scope['user'].username}] Disconnect cleanup completed")

    def _get_frame(self, cap):
        # Read the frame
        ret, frame = cap.read()
        # Check if the frame was read successfully
        if not ret:
            return None
        # Convert BGR to RGB color space
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = PIL.Image.fromarray(frame_rgb)
        img.thumbnail([1024, 1024])

        image_io = io.BytesIO()
        img.save(image_io, format="jpeg")
        image_io.seek(0)

        mime_type = "image/jpeg"
        image_bytes = image_io.read()
        return {"mime_type": mime_type, "data": base64.b64encode(image_bytes).decode()}

    async def get_frames(self):
        cap = await asyncio.to_thread(cv2.VideoCapture, 0)
        try:
            while True:
                frame = await asyncio.to_thread(self._get_frame, cap)
                if frame is None:
                    break
                await asyncio.sleep(1.0)
                await self.out_queue.put(frame)
        finally:
            cap.release()

    def _get_screen(self):
        sct = mss.mss()
        monitor = sct.monitors[0]

        i = sct.grab(monitor)

        mime_type = "image/jpeg"
        image_bytes = mss.tools.to_png(i.rgb, i.size)
        img = PIL.Image.open(io.BytesIO(image_bytes))

        image_io = io.BytesIO()
        img.save(image_io, format="jpeg")
        image_io.seek(0)

        image_bytes = image_io.read()
        return {"mime_type": mime_type, "data": base64.b64encode(image_bytes).decode()}

    async def get_screen(self):
        while True:
            frame = await asyncio.to_thread(self._get_screen)
            if frame is None:
                break
            await asyncio.sleep(1.0)
            await self.out_queue.put(frame)

    async def send_realtime(self):
        while True:
            msg = await self.out_queue.get()
            await self.session.send(input=msg)

    async def listen_audio(self):
        mic_info = pya.get_default_input_device_info()
        self.audio_stream = await asyncio.to_thread(
            pya.open,
            format=FORMAT,
            channels=CHANNELS,
            rate=SEND_SAMPLE_RATE,
            input=True,
            input_device_index=mic_info["index"],
            frames_per_buffer=CHUNK_SIZE,
        )
        if __debug__:
            kwargs = {"exception_on_overflow": False}
        else:
            kwargs = {}
        while True:
            data = await asyncio.to_thread(self.audio_stream.read, CHUNK_SIZE, **kwargs)

            if not self.is_system_speaking:
                # Normal operation - send all audio when system is not speaking
                await self.out_queue.put({"data": data, "mime_type": "audio/pcm"})
                # Reset barge-in counter when not speaking
                self.barge_in_counter = 0
            else:
                # System is speaking - check for barge-in
                audio_level_db = calculate_rms(data)

                if audio_level_db > BARGE_IN_THRESHOLD_DB:
                    # Audio is loud enough - increment counter
                    self.barge_in_counter += 1

                    # If sustained loud audio detected, allow barge-in
                    if self.barge_in_counter >= BARGE_IN_MIN_DURATION:
                        print(f"[{self.scope['user'].username}] Barge-in detected ({audio_level_db:.1f}dB, {self.barge_in_counter} chunks) - stopping system speech")

                        # Stop system speech immediately
                        self.is_system_speaking = False
                        self.last_audio_received = None

                        # Clear any queued audio to stop playback
                        try:
                            while not self.audio_in_queue.empty():
                                self.audio_in_queue.get_nowait()
                        except Exception:
                            pass

                        # Send barge-in audio to Gemini
                        await self.out_queue.put({"data": data, "mime_type": "audio/pcm"})

                        # Reset counter after successful barge-in
                        self.barge_in_counter = 0
                else:
                    # Audio not loud enough - reset counter
                    self.barge_in_counter = 0

                # Small delay to prevent tight loop when system is speaking
                await asyncio.sleep(0.01)

    async def receive_audio(self):
        "Background task to read from the websocket and write pcm chunks to the output queue"
        from django.core.cache import cache
        
        while True:
            try:
                # Single point of receiving - handles all message types
                async for response in self.session.receive():
                    # Handle audio data
                    if data := response.data:
                        self.audio_in_queue.put_nowait(data)
                        continue
                    
                    # Handle text responses
                    if text := response.text:
                        await self.send(text_data=json.dumps({
                            "type": "response",
                            "text": text
                        }))
                        continue

                    # Handle input transcripts (user speech-to-text)
                    input_trans = None
                    # Support older attribute names and new ServerContent fields
                    if hasattr(response, 'transcript_input') and response.transcript_input:
                        input_trans = response.transcript_input
                    elif getattr(response, 'server_content', None) and getattr(response.server_content, 'input_transcription', None):
                        input_trans = response.server_content.input_transcription
                    elif getattr(response, 'input_transcription', None):
                        input_trans = response.input_transcription

                    if input_trans:
                        payload = {
                            "type": "transcript_input",
                            "text": input_trans.text,
                            "is_final": getattr(input_trans, 'is_final', getattr(input_trans, 'final', True))
                        }
                        if getattr(input_trans, 'language', None):
                            payload['language'] = input_trans.language
                        if getattr(input_trans, 'confidence', None) is not None:
                            payload['confidence'] = getattr(input_trans, 'confidence')
                        await self.send(text_data=json.dumps(payload))
                        continue

                    # Handle output transcripts (AI speech-to-text)
                    output_trans = None
                    if hasattr(response, 'transcript_output') and response.transcript_output:
                        output_trans = response.transcript_output
                    elif getattr(response, 'server_content', None) and getattr(response.server_content, 'output_transcription', None):
                        output_trans = response.server_content.output_transcription
                    elif getattr(response, 'output_transcription', None):
                        output_trans = response.output_transcription

                    if output_trans:
                        payload = {
                            "type": "transcript_output",
                            "text": output_trans.text
                        }
                        if getattr(output_trans, 'language', None):
                            payload['language'] = output_trans.language
                        if getattr(output_trans, 'confidence', None) is not None:
                            payload['confidence'] = getattr(output_trans, 'confidence')
                        await self.send(text_data=json.dumps(payload))
                        continue
                    
                    # Handle session resumption updates
                    if response.session_resumption_update:
                        update = response.session_resumption_update
                        if update.resumable and update.new_handle:
                            print(f"[{self.scope['user'].username}] Received new session handle: {update.new_handle}")
                            # Store new handle in cache for 2 hours
                            cache.set(
                                f"session_handle_{self.scope['user'].id}",
                                update.new_handle,
                                7200
                            )
                            await self.send(text_data=json.dumps({
                                "type": "session_update",
                                "handle": update.new_handle
                            }))
                        continue

                    # Handle GoAway messages
                    if response.go_away:
                        await self.send(text_data=json.dumps({
                            "type": "go_away",
                            "time_left": response.go_away.time_left.total_seconds()
                        }))
                        continue

                    # Handle generation complete
                    if response.server_content and response.server_content.generation_complete:
                        await self.send(text_data=json.dumps({
                            "type": "generation_complete"
                        }))
                        continue
                        
            except Exception as e:
                await self.send(text_data=json.dumps({
                    "type": "error",
                    "message": f"Audio receive error: {str(e)}"
                }))
                await asyncio.sleep(1)  # Prevent tight loop on errors
                break

            # Clear audio queue on interruption or error
            while not self.audio_in_queue.empty():
                self.audio_in_queue.get_nowait()

    async def monitor_speech_end(self):
        """Monitor when system speech ends and reset the speaking flag"""
        while True:
            await asyncio.sleep(0.1)  # Check every 100ms

            if self.is_system_speaking and self.last_audio_received:
                current_time = asyncio.get_event_loop().time()
                time_since_last_audio = current_time - self.last_audio_received

                # If no audio received for 500ms, consider speech ended
                if time_since_last_audio > 0.5:  # 500ms threshold
                    self.is_system_speaking = False
                    self.last_audio_received = None
                    print(f"[{self.scope['user'].username}] System stopped speaking")

    async def play_audio(self):
        stream = await asyncio.to_thread(
            pya.open,
            format=FORMAT,
            channels=CHANNELS,
            rate=RECEIVE_SAMPLE_RATE,
            output=True,
        )
        try:
            while True:
                bytestream = await self.audio_in_queue.get()

                # Set system speaking flag when we start receiving audio
                if not self.is_system_speaking:
                    self.is_system_speaking = True
                    self.last_audio_received = asyncio.get_event_loop().time()
                    print(f"[{self.scope['user'].username}] System started speaking")

                # Update timestamp for speech monitoring
                self.last_audio_received = asyncio.get_event_loop().time()

                await asyncio.to_thread(stream.write, bytestream)
        finally:
            stream.close()

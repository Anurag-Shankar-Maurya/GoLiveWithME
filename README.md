# GoLiveWithMe - Gemini Live Audio Streaming

A Django-based real-time audio streaming application using Google's Gemini Live API, featuring advanced voice interaction capabilities.

## Features

### 🎤 Real-Time Audio Streaming
- Bidirectional audio communication with Gemini AI
- Low-latency WebSocket-based streaming
- Support for multiple audio formats and sample rates

### 🎥 Multimodal Input
- **Audio**: Real-time microphone input with voice activity detection
- **Camera**: Live video streaming with computer vision
- **Screen**: Screen capture and sharing capabilities
- Dynamic mode switching during sessions

### 🧠 Advanced AI Features
- **Multiple Voices**: Aoede, Kore, Charon, Fenrir, Puck
- **Thinking Mode**: Configurable reasoning with token budgets
- **Voice Activity Detection**: Automatic speech detection with customizable sensitivity
- **Transcription**: Real-time speech-to-text for input and output
- **Affective Dialog**: Emotional intelligence features (v1alpha)
- **Proactive Audio**: AI-initiated conversations (v1alpha)

### 🔧 Configuration Options
- Response modalities (Audio/Text)
- Media resolution settings (Low/Medium/High)
- Temperature and Top-P controls
- Turn coverage options
- Session resumption with ephemeral tokens

### 🛠️ Tools Integration
- Google Search integration
- Extensible tool framework for custom integrations

## Setup

### Prerequisites
- Python 3.9+
- pip
- Virtual environment (recommended)

### Installation

1. **Clone and setup virtual environment:**
```bash
git clone <repository-url>
cd GoLiveWithMe
python -m venv .venv
source .venv/Scripts/activate  # Windows
# or
source .venv/bin/activate      # Linux/Mac
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure environment variables:**

Create a `.env` file in the project root:
```env
# Required: Get your API key from https://aistudio.google.com/app/apikey
GEMINI_API_KEY=your_actual_gemini_api_key_here

# Django settings
DEBUG=True
SECRET_KEY=django-insecure-change-this-in-production-please
```

4. **Run database migrations:**
```bash
python manage.py migrate
```

5. **Start the development server:**
```bash
python manage.py runserver
```

6. **Access the application:**
- Open http://127.0.0.1:8000/ in your browser
- Navigate to `/live-audio/` for the main interface

### Important Notes

- **API Key Required**: The application will not work without a valid Gemini API key
- **Audio Permissions**: Grant microphone permissions in your browser when prompted
- **Stable Connection**: Avoid refreshing the page during active sessions to prevent crashes
- **Session Limits**: Audio sessions are limited to 15 minutes, multimodal sessions to 2 minutes

## API Key Setup

1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Create a new API key
3. Add it to your `.env` file as `GEMINI_API_KEY`

## Usage

### Basic Operation
1. Click the **"Run"** button to start a live session
2. Configure settings in the left sidebar before or during the session
3. Speak into your microphone for real-time interaction
4. Use the mode toggles to enable camera/screen sharing

### Configuration Options

#### Voice & Audio
- **Voice**: Select from available AI voices
- **Response Modality**: Choose Audio or Text responses
- **Resolution**: Set media quality (affects performance)

#### Native Features (Beta)
- **Affective Dialog**: Enables emotional intelligence (requires v1alpha API)
- **Proactive Audio**: Allows AI to initiate conversations (requires v1alpha API)

#### Thinking Mode
- **Enable Thinking**: Activates reasoning capabilities
- **Budget**: Token limit for thinking operations (max 16K)

#### Voice Detection
- **Auto VAD**: Automatic speech detection
- **Sensitivity**: Start/End speech detection thresholds
- **Silence Duration**: Timeout for speech end detection

#### Transcription
- **Input Transcript**: Show real-time speech-to-text
- **Output Transcript**: Show AI response transcription
- **Turn Coverage**: Control input inclusion in responses

## Architecture

### Backend
- **Django Channels**: WebSocket support for real-time communication
- **Daphne**: ASGI server for async operations
- **Google GenAI SDK**: Official Gemini API client

### Frontend
- **Vanilla JavaScript**: No framework dependencies
- **Tailwind CSS**: Utility-first styling
- **Material Design**: Google-inspired UI components

### Key Components
- `LiveAudioConsumer`: Main WebSocket consumer handling Gemini sessions
- `live_audio.html`: Complete UI with configuration panels
- Session management with ephemeral tokens for continuity

## API Documentation

The implementation covers all features from the Gemini Live API:

- [Live API Overview](https://ai.google.dev/gemini-api/docs/live)
- [Audio Streaming Guide](https://ai.google.dev/gemini-api/docs/live-guide)
- [Tools Integration](https://ai.google.dev/gemini-api/docs/live-tools)
- [Session Management](https://ai.google.dev/gemini-api/docs/live-session)
- [Ephemeral Tokens](https://ai.google.dev/gemini-api/docs/ephemeral-tokens)

## Security Considerations

- API keys are loaded from environment variables
- User authentication required for WebSocket connections
- Session handles cached securely with expiration
- Input validation and error handling

## Troubleshooting

### Common Issues

1. **"API key not found"**
   - Ensure `GEMINI_API_KEY` is set in `.env`
   - Restart the server after adding the key

2. **"Connection failed"**
   - Check internet connectivity
   - Verify API key validity
   - Check browser console for WebSocket errors

3. **Audio not working**
   - Grant microphone permissions in browser
   - Check audio device settings
   - Ensure PyAudio dependencies are installed

4. **Camera/Screen sharing not working**
   - Grant camera/screen permissions
   - Check OpenCV installation
   - Verify device availability

### Development

For development with hot reloading:
```bash
python manage.py runserver --noreload
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

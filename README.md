# GoLiveWithMe - Real-Time Multimodal AI Platform

A Django-based real-time audio streaming application using Google's Gemini Live API, featuring advanced voice interaction capabilities with multimodal input support (audio, video, and screen sharing).

## Features

### 🎤 Real-Time Audio Streaming
- Bidirectional audio communication with Gemini AI
- Low-latency WebSocket-based streaming
- Support for multiple audio formats and sample rates
- Voice Activity Detection (VAD) with configurable sensitivity

### 🎥 Multimodal Input
- **Audio**: Real-time microphone input with voice activity detection
- **Camera**: Live video streaming with computer vision
- **Screen**: Screen capture and sharing capabilities
- Dynamic mode switching during sessions

### 🧠 Advanced AI Features
- **Multiple Voices**: Aoede, Kore, Charon, Fenrir, Puck
- **Thinking Mode**: Configurable reasoning with token budgets (up to 16K)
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

## Installation & Setup

### Prerequisites
- Python 3.9 or higher
- pip package manager
- Virtual environment (recommended)

### Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Anurag-Shankar-Maurya/GoLiveWithME.git
   cd GoLiveWithMe
   ```

2. **Create and activate virtual environment:**
   ```bash
   python -m venv .venv
   # On Windows:
   .venv\Scripts\activate
   # On macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables:**

   Create a `.env` file in the project root:
   ```env
   # Required: Get your API key from https://aistudio.google.com/app/apikey
   GEMINI_API_KEY=your_actual_gemini_api_key_here

   # Django settings (change these for production!)
   DEBUG=True
   SECRET_KEY=django-insecure-change-this-in-production-please
   ```

5. **Run database migrations:**
   ```bash
   python manage.py migrate
   ```

6. **Start the development server:**
   ```bash
   python manage.py runserver
   ```

7. **Access the application:**
   - Open http://127.0.0.1:8000/ in your browser
   - Navigate to `/live-audio/` for the main interface

## Configuration

### Environment Variables

The application uses the following environment variables (defined in `.env`):

- `GEMINI_API_KEY` (required): Your Google Gemini API key from [Google AI Studio](https://aistudio.google.com/app/apikey)
- `DEBUG` (optional): Enable/disable Django debug mode (default: True)
- `SECRET_KEY` (optional): Django secret key (generate a new one for production)
- `ALLOWED_HOSTS` (optional): Comma-separated list of allowed host domains (default: localhost,127.0.0.1)
- `CORS_ALLOWED_ORIGINS` (optional): Comma-separated list of allowed CORS origins (default: http://localhost:3000,http://127.0.0.1:3000)
- `CORS_ALLOW_CREDENTIALS` (optional): Allow credentials in CORS requests (default: True)
- `CORS_ALLOW_METHODS` (optional): Allowed HTTP methods for CORS (default: GET,POST,PUT,PATCH,DELETE,OPTIONS)
- `CORS_ALLOW_HEADERS` (optional): Allowed headers for CORS requests

### Django Settings

Key configuration in `GoLiveWithMe/settings.py`:

```python
# Gemini API Security Configuration
GEMINI_CONFIG_LIMITS = {
    'MAX_THINKING_BUDGET': 16000,
    'ENABLED_VOICES': ['Aoede', 'Kore', 'Charon', 'Fenrir'],
    'ALLOWED_MODALITIES': ['AUDIO', 'TEXT'],
    'V1ALPHA_WHITELIST': ['affective_dialog', 'proactive_audio']
}
```

### Database Configuration

The project uses SQLite by default. For production deployments, consider PostgreSQL:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'golivewithme_db',
        'USER': 'your_db_user',
        'PASSWORD': 'your_db_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

## Usage

### Basic Operation

1. **Start a Session**: Click the **"Run"** button to initiate a live session
2. **Configure Settings**: Use the left sidebar to adjust settings before or during the session
3. **Interact**: Speak into your microphone for real-time conversation
4. **Multimodal Input**: Toggle camera/screen sharing modes as needed

### Advanced Configuration

#### Voice & Audio Settings
- **Voice Selection**: Choose from available AI voices (Aoede, Kore, Charon, Fenrir, Puck)
- **Response Modality**: Select Audio or Text responses
- **Resolution**: Set media quality affecting performance (Low/Medium/High)

#### AI Features
- **Thinking Mode**: Enable reasoning capabilities with token budget allocation
- **Affective Dialog**: Enable emotional intelligence (requires v1alpha API)
- **Proactive Audio**: Allow AI to initiate conversations (requires v1alpha API)

#### Voice Activity Detection
- **Auto VAD**: Automatic speech detection
- **Sensitivity**: Adjust start/end speech detection thresholds
- **Silence Duration**: Configure timeout for speech end detection

#### Transcription Settings
- **Input Transcript**: Display real-time speech-to-text for user input
- **Output Transcript**: Show AI response transcription
- **Turn Coverage**: Control input inclusion in responses

## Project Structure

```
GoLiveWithMe/
├── apps/                           # Django applications
│   ├── liveAudio/                  # Core streaming functionality
│   │   ├── consumers.py            # WebSocket consumers
│   │   ├── models.py               # Data models
│   │   ├── routing.py              # URL routing for WebSockets
│   │   ├── templates/              # HTML templates
│   │   │   └── liveAudio/
│   │   │       └── live_audio.html # Main interface
│   │   └── views.py                # HTTP views
│   └── users/                      # User authentication
│       ├── models.py               # User models
│       ├── templates/              # Auth templates
│       │   └── registration/
│       └── views.py                # Auth views
├── GoLiveWithMe/                   # Project configuration
│   ├── settings.py                 # Django settings
│   ├── urls.py                     # Main URL configuration
│   ├── asgi.py                     # ASGI configuration
│   └── wsgi.py                     # WSGI configuration
├── templates/                      # Global templates
│   ├── base.html                   # Base template
│   └── home.html                   # Home page
├── staticfiles/                    # Static assets
├── manage.py                       # Django management script
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

## Technologies & Dependencies

### Core Framework
- **Django 6.0.1**: Web framework
- **Channels 4.3.2**: WebSocket support for real-time communication
- **Daphne 4.2.1**: ASGI server for async operations

### AI & APIs
- **Google GenAI 1.57.0**: Official Gemini API client
- **Tenacity 9.1.2**: Retry logic for API calls

### Multimedia Processing
- **OpenCV 4.12.0**: Computer vision and video processing
- **PyAudio 0.2.14**: Audio input/output
- **Pillow 12.1.0**: Image processing
- **MSS 10.1.0**: Screen capture functionality

### Web & Networking
- **WebSockets 15.0.1**: Real-time communication
- **Twisted 25.5.0**: Networking framework
- **Autobahn 25.12.2**: WebSocket implementation
- **HTTPX 0.28.1**: HTTP client

### Utilities
- **Python-dotenv 1.2.1**: Environment variable management
- **NumPy 2.2.6**: Numerical computing
- **Pydantic 2.12.5**: Data validation

## Testing

The project includes comprehensive test coverage. To run tests:

### Run All Tests
```bash
python manage.py test
```

### Run Specific App Tests
```bash
python manage.py test apps.liveAudio
python manage.py test apps.users
```

### Run with Coverage (if coverage is installed)
```bash
coverage run manage.py test
coverage report
```

### Test Structure
- `apps/liveAudio/tests.py`: Streaming functionality tests
- `apps/users/tests.py`: Authentication tests

## Contributing

We welcome contributions! Please follow these guidelines:

1. **Fork the repository** on GitHub
2. **Create a feature branch**: `git checkout -b feature/your-feature-name`
3. **Make your changes** following the project's coding standards
4. **Add tests** for new functionality
5. **Commit your changes**: `git commit -am 'Add some feature'`
6. **Push to the branch**: `git push origin feature/your-feature-name`
7. **Submit a pull request**

### Development Setup
```bash
# Clone your fork
git clone https://github.com/your-username/GoLiveWithMe.git
cd GoLiveWithMe

# Create virtual environment and install dependencies
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt

# Install development dependencies (if any)
pip install -r requirements-dev.txt  # if exists

# Run migrations and tests
python manage.py migrate
python manage.py test

# Start development server
python manage.py runserver --noreload  # for hot reloading
```

### Coding Standards
- Follow PEP 8 style guidelines
- Use descriptive variable and function names
- Add docstrings to functions and classes
- Write comprehensive tests for new features

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contact & Authors

**Project Maintainer**: Anurag Shankar Maurya
- **GitHub**: [@Anurag-Shankar-Maurya](https://github.com/Anurag-Shankar-Maurya)
- **Repository**: [https://github.com/Anurag-Shankar-Maurya/GoLiveWithME](https://github.com/Anurag-Shankar-Maurya/GoLiveWithME)

## Troubleshooting & FAQ

### Common Issues

#### 1. **"API key not found" Error**
- Ensure `GEMINI_API_KEY` is set in your `.env` file
- Restart the development server after adding the key
- Verify your API key is valid at [Google AI Studio](https://aistudio.google.com/app/apikey)

#### 2. **WebSocket Connection Failed**
- Check internet connectivity
- Verify the server is running on the correct port
- Check browser console for WebSocket errors
- Ensure no firewall is blocking WebSocket connections

#### 3. **Audio/Microphone Not Working**
- Grant microphone permissions in your browser when prompted
- Check audio device settings in your operating system
- Ensure PyAudio dependencies are properly installed
- Test microphone access in browser developer tools

#### 4. **Camera/Screen Sharing Issues**
- Grant camera/screen permissions in browser
- Check OpenCV installation: `python -c "import cv2; print(cv2.__version__)"`
- Verify camera/screen sharing device availability
- Ensure HTTPS for screen sharing (required by browsers)

#### 5. **Voice Selection Errors**
- Verify the selected voice is in the `ENABLED_VOICES` list in settings
- Check if you're using v1alpha features that require special API access
- Confirm your Gemini API key has the necessary permissions

#### 6. **Session Timeouts**
- Audio sessions are limited to 15 minutes
- Multimodal sessions are limited to 2 minutes
- Use ephemeral tokens for session resumption

### Performance Tips
- Use lower resolution settings for better performance
- Close unused browser tabs to free resources
- Ensure stable internet connection for real-time features
- Use wired connection instead of WiFi when possible

### Development Issues
- **Hot reloading not working**: Use `python manage.py runserver --noreload`
- **Database migrations failing**: Run `python manage.py makemigrations` first
- **Static files not loading**: Run `python manage.py collectstatic`

### Getting Help
If you encounter issues not covered here:
1. Check the browser console for JavaScript errors
2. Review Django logs for server-side errors
3. Search existing GitHub issues
4. Create a new issue with detailed information about your setup and error

---

**Important Notes:**
- **API Key Required**: The application will not function without a valid Gemini API key
- **Browser Compatibility**: Use modern browsers (Chrome, Firefox, Safari, Edge) with WebRTC support
- **Session Limits**: Be aware of Gemini API session duration limits
- **Security**: Never commit API keys or sensitive configuration to version control
